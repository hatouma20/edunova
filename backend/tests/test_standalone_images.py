"""Import d'un document et images pour les séries sans cours : elles restent à l'enseignant."""

import re
import uuid

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.modules.courses import images
from app.modules.courses.models import LessonImage
from tests.conftest import Signup
from tests.helpers import approved_teacher
from tests.test_assessments import OPEN, payload
from tests.test_courses import published_course
from tests.test_import_rich import rich_document

IMPORT = "/api/v1/teacher/import"
NEW = "/api/v1/teacher/assessments"
REFERENCE = re.compile(r"!\[[^\]]*\]\(img:([0-9a-f-]{36})\)")


def imported(teacher: TestClient) -> tuple[str, str]:
    """Importe le document d'essai : texte repris dans l'énoncé et identifiant de son image."""
    draft = teacher.post(IMPORT, content=rich_document())
    assert draft.status_code == 200, draft.text
    content = "\n\n".join(part["content"] for part in draft.json()["lessons"])
    found = REFERENCE.search(content)
    assert found is not None
    return content, found.group(1)


def series(teacher: TestClient, prompt: str) -> dict[str, str]:
    body = {**payload("homework", questions=[{**OPEN, "prompt": prompt}]), "subject": "math"}
    created = teacher.post(NEW, json={**body, "level": "b7"})
    assert created.status_code == 201, created.text
    work: dict[str, str] = created.json()
    assert teacher.post(f"{NEW}/{work['id']}/publish", json={"published": True}).is_success
    return work


def test_a_document_is_imported_without_a_course(signup: Signup, admin: TestClient) -> None:
    teacher, _ = approved_teacher(signup, admin)
    content, image = imported(teacher)

    assert "fraction" in content.lower()
    assert (
        teacher.get(f"/api/v1/teacher/images/{image}").headers["content-type"].startswith("image/")
    )


def test_nobody_but_a_teacher_imports(signup: Signup, admin: TestClient) -> None:
    approved_teacher(signup, admin)
    assert signup("student", "eleve@example.com").post(IMPORT, content=b"x").status_code == 403
    assert signup("parent", "parent@example.com").post(IMPORT, content=b"x").status_code == 403


def test_an_empty_or_unreadable_file_is_refused(signup: Signup, admin: TestClient) -> None:
    teacher, _ = approved_teacher(signup, admin)
    assert teacher.post(IMPORT, content=b"").status_code in (415, 422)


def test_another_teacher_cannot_read_the_image(signup: Signup, admin: TestClient) -> None:
    teacher, _ = approved_teacher(signup, admin)
    _, image = imported(teacher)
    other, _ = approved_teacher(signup, admin, "autre.prof@example.com")

    assert other.get(f"/api/v1/teacher/images/{image}").status_code == 404
    assert other.get(f"/api/v1/teacher/images/{uuid.uuid4()}").status_code == 404


def test_the_students_of_the_series_read_its_images_and_others_do_not(
    signup: Signup, admin: TestClient
) -> None:
    teacher, _ = approved_teacher(signup, admin)
    course_id, _ = published_course(teacher)  # mathématiques, niveau b7
    inside = signup("student", "dedans@example.com")
    inside.post(f"/api/v1/courses/{course_id}/enroll", json={})
    outside = signup("student", "dehors@example.com")
    content, image = imported(teacher)
    work = series(teacher, content)
    url = f"/api/v1/assessments/{work['id']}/images/{image}"

    assert inside.get(url).status_code == 200
    assert inside.get(url).headers["content-type"].startswith("image/")
    assert outside.get(url).status_code == 404
    assert inside.get(f"/api/v1/assessments/{work['id']}/images/{uuid.uuid4()}").status_code == 404


def test_an_image_the_series_does_not_cite_stays_private(signup: Signup, admin: TestClient) -> None:
    teacher, _ = approved_teacher(signup, admin)
    course_id, _ = published_course(teacher)
    student = signup("student")
    student.post(f"/api/v1/courses/{course_id}/enroll", json={})
    _, image = imported(teacher)
    work = series(teacher, "Une question sans image.")

    assert student.get(f"/api/v1/assessments/{work['id']}/images/{image}").status_code == 404


def test_course_images_are_not_served_through_a_series(signup: Signup, admin: TestClient) -> None:
    teacher, _ = approved_teacher(signup, admin)
    course_id, _ = published_course(teacher)
    student = signup("student")
    student.post(f"/api/v1/courses/{course_id}/enroll", json={})
    draft = teacher.post(
        f"/api/v1/teacher/courses/{course_id}/import", content=rich_document()
    ).json()
    found = REFERENCE.search(draft["lessons"][0]["content"])
    assert found is not None
    work = series(teacher, draft["lessons"][0]["content"])

    # L'image d'un cours se lit par son cours, pas par une série sans cours.
    assert (
        student.get(f"/api/v1/assessments/{work['id']}/images/{found.group(1)}").status_code == 404
    )
    assert teacher.get(f"/api/v1/teacher/images/{found.group(1)}").status_code == 404


def test_abandoned_images_are_cleaned_but_cited_ones_are_kept(
    app: FastAPI, signup: Signup, admin: TestClient
) -> None:
    teacher, _ = approved_teacher(signup, admin)
    content, kept = imported(teacher)
    series(teacher, content)
    _, lost = imported(teacher)  # deuxième import, jamais enregistré
    with app.state.session_factory() as db:
        db.execute(text("UPDATE lesson_images SET created_at = now() - interval '3 hours'"))
        db.commit()

    imported(teacher)  # le prochain import fait le ménage

    assert teacher.get(f"/api/v1/teacher/images/{kept}").status_code == 200
    assert teacher.get(f"/api/v1/teacher/images/{lost}").status_code == 404


def test_the_space_of_a_teacher_is_limited(app: FastAPI, signup: Signup, admin: TestClient) -> None:
    teacher, teacher_id = approved_teacher(signup, admin)
    with app.state.session_factory() as db:
        db.add(
            LessonImage(
                teacher_id=uuid.UUID(teacher_id),
                content_type="image/png",
                size=images.COURSE_QUOTA,
                data=b"x",
            )
        )
        db.commit()

    assert teacher.post(IMPORT, content=rich_document()).status_code == 409
