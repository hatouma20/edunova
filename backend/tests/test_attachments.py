"""Fichiers PDF joints aux leçons."""

import pytest
from fastapi.testclient import TestClient
from httpx2 import Response

from app.modules.courses import attachments
from tests.conftest import Signup
from tests.helpers import approved_teacher
from tests.test_courses import COURSE, LESSON, published_course

PDF = b"%PDF-1.7\nfiche de revision\n%%EOF\n"


def upload(
    teacher: TestClient,
    lesson_id: str,
    data: bytes = PDF,
    filename: str = "fiche.pdf",
    content_type: str = "application/pdf",
) -> Response:
    return teacher.post(
        f"/api/v1/teacher/lessons/{lesson_id}/attachments",
        params={"filename": filename},
        content=data,
        headers={"Content-Type": content_type},
    )


def draft_lesson(teacher: TestClient) -> str:
    course_id = teacher.post("/api/v1/teacher/courses", json=COURSE).json()["id"]
    url = f"/api/v1/teacher/courses/{course_id}/lessons"
    return teacher.post(url, json=LESSON).json()["id"]


def code(response: Response) -> str:
    return response.json()["error"]["code"]


def test_an_enrolled_student_downloads_the_teachers_pdf(signup: Signup, admin: TestClient) -> None:
    teacher, _ = approved_teacher(signup, admin)
    course_id, lesson_id = published_course(teacher)
    created = upload(teacher, lesson_id, filename="تمارين الكسور.pdf")
    student = signup("student")
    student.post(f"/api/v1/courses/{course_id}/enroll", json={})

    listed = student.get(f"/api/v1/lessons/{lesson_id}").json()["attachments"]
    download = student.get(f"/api/v1/attachments/{listed[0]['id']}")

    assert created.status_code == 201
    assert listed == [
        {"id": created.json()["id"], "filename": "تمارين الكسور.pdf", "size": len(PDF)}
    ]
    assert download.content == PDF
    assert download.headers["content-type"] == "application/pdf"
    disposition = download.headers["content-disposition"]
    assert disposition.startswith("attachment;")
    assert "filename*=UTF-8''%D8%AA" in disposition
    assert download.headers["x-content-type-options"] == "nosniff"


def test_a_pdf_is_as_private_as_its_lesson(
    client: TestClient, signup: Signup, admin: TestClient
) -> None:
    teacher, _ = approved_teacher(signup, admin)
    course_id, lesson_id = published_course(teacher)
    url = f"/api/v1/attachments/{upload(teacher, lesson_id).json()['id']}"
    stranger = signup("student")

    assert client.get(url).status_code == 401
    assert stranger.get(url).status_code == 404
    assert teacher.get(url).status_code == 200
    assert admin.get(url).status_code == 200

    stranger.post(f"/api/v1/courses/{course_id}/enroll", json={})
    teacher.post(f"/api/v1/teacher/courses/{course_id}/publish", json={"published": False})
    assert stranger.get(url).status_code == 404


def test_only_the_approved_author_adds_or_removes_files(signup: Signup, admin: TestClient) -> None:
    newcomer = signup("teacher", "new@example.com")
    assert code(upload(newcomer, draft_lesson(newcomer))) == "profile_not_approved"

    teacher, _ = approved_teacher(signup, admin)
    lesson_id = draft_lesson(teacher)
    intruder, _ = approved_teacher(signup, admin, "other@example.com")
    attachment_id = upload(teacher, lesson_id).json()["id"]
    url = f"/api/v1/teacher/attachments/{attachment_id}"

    assert upload(intruder, lesson_id).status_code == 404
    assert intruder.delete(url).status_code == 404
    assert signup("student").delete(url).status_code == 403
    assert teacher.delete(url).status_code == 204
    assert teacher.get(f"/api/v1/attachments/{attachment_id}").status_code == 404
    assert teacher.get(f"/api/v1/teacher/lessons/{lesson_id}").json()["attachments"] == []


def test_only_reasonably_sized_pdfs_are_accepted(signup: Signup, admin: TestClient) -> None:
    teacher, _ = approved_teacher(signup, admin)
    lesson_id = draft_lesson(teacher)

    assert code(upload(teacher, lesson_id, data=b"<html></html>")) == "not_a_pdf"
    assert code(upload(teacher, lesson_id, content_type="text/html")) == "not_a_pdf"
    big = b"%PDF-" + b"0" * attachments.MAX_SIZE
    response = upload(teacher, lesson_id, data=big)
    assert (response.status_code, code(response)) == (413, "file_too_large")


@pytest.mark.parametrize(
    ("given", "stored"),
    [
        ("../../etc/passwd", "passwd.pdf"),
        ("C:\\cours\\Fiche.PDF", "Fiche.pdf"),
        ("fdp.\u202eexe", "fdp.exe.pdf"),
        ("  ..  ", "document.pdf"),
        ("a" * 300 + ".pdf", "a" * 150 + ".pdf"),
    ],
)
def test_file_names_are_cleaned(given: str, stored: str) -> None:
    assert attachments.safe_filename(given) == stored


def test_a_lesson_and_a_teacher_have_limited_room(
    signup: Signup, admin: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    teacher, _ = approved_teacher(signup, admin)
    first, second = draft_lesson(teacher), draft_lesson(teacher)
    for _ in range(3):
        assert upload(teacher, first).status_code == 201

    assert code(upload(teacher, first)) == "too_many_files"

    monkeypatch.setattr(attachments, "TEACHER_QUOTA", len(PDF) * 4)
    assert upload(teacher, second).status_code == 201
    assert code(upload(teacher, second)) == "quota_exceeded"
