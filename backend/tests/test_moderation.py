"""Signalement d'une leçon et retrait d'un cours par l'administration."""

from typing import Any

from fastapi.testclient import TestClient

from tests.conftest import Signup
from tests.helpers import approved_teacher
from tests.test_courses import published_course

REPORTS = "/api/v1/admin/reports"


def enrolled(signup: Signup, course_id: str, email: str = "student@example.com") -> TestClient:
    student = signup("student", email)
    assert student.post(f"/api/v1/courses/{course_id}/enroll", json={}).status_code == 204
    return student


def report(client: TestClient, lesson_id: str, reason: str = "Une réponse est fausse.") -> Any:
    return client.post(f"/api/v1/lessons/{lesson_id}/report", json={"reason": reason})


def notification_types(client: TestClient) -> list[str]:
    return [item["type"] for item in client.get("/api/v1/notifications").json()["items"]]


def open_reports(admin: TestClient) -> list[dict[str, Any]]:
    return list(admin.get(REPORTS).json()["open"])


def test_an_enrolled_student_reports_a_lesson_once(signup: Signup, admin: TestClient) -> None:
    teacher, _ = approved_teacher(signup, admin)
    course_id, lesson_id = published_course(teacher)
    student = enrolled(signup, course_id)
    outsider = signup("student", "other@example.com")

    assert report(outsider, lesson_id).status_code == 404
    assert report(teacher, lesson_id).status_code == 403
    assert report(student, lesson_id, "  ").status_code == 422
    assert report(student, lesson_id).status_code == 204
    assert report(student, lesson_id).status_code == 204

    [entry] = open_reports(admin)
    assert (entry["lesson_id"], entry["reason"], entry["reporter_role"]) == (
        lesson_id,
        "Une réponse est fausse.",
        "student",
    )
    assert "student@example.com" not in admin.get(REPORTS).text  # le nom n'est pas nécessaire
    assert notification_types(admin) == ["content_reported"]


def test_a_blocked_course_stays_offline_until_the_admin_lifts_it(
    signup: Signup, admin: TestClient
) -> None:
    teacher, _ = approved_teacher(signup, admin)
    course_id, lesson_id = published_course(teacher)
    student = enrolled(signup, course_id)
    report(student, lesson_id)
    [entry] = open_reports(admin)
    url = f"{REPORTS}/{entry['id']}"
    publish = f"/api/v1/teacher/courses/{course_id}/publish"

    assert admin.post(url, json={"block": True}).status_code == 422  # le motif est obligatoire
    assert teacher.post(url, json={"block": False}).status_code == 403
    assert admin.post(url, json={"block": True, "note": "Corrigez la réponse."}).status_code == 204

    assert open_reports(admin) == []
    assert student.get(f"/api/v1/lessons/{lesson_id}").status_code == 404
    assert student.get(f"/api/v1/courses/{course_id}").status_code == 404
    [course] = teacher.get("/api/v1/teacher/courses").json()
    assert (course["status"], course["blocked_note"]) == ("draft", "Corrigez la réponse.")
    refused = teacher.post(publish, json={"published": True})
    assert (refused.status_code, refused.json()["error"]["code"]) == (409, "course_blocked")
    deletion = teacher.delete(f"/api/v1/teacher/courses/{course_id}")
    assert deletion.json()["error"]["code"] == "course_blocked"
    assert "course_blocked" in notification_types(teacher)
    assert [c["course_id"] for c in admin.get(REPORTS).json()["blocked"]] == [course_id]

    assert admin.delete(f"/api/v1/admin/courses/{course_id}/block").status_code == 204

    assert teacher.post(publish, json={"published": True}).status_code == 200
    assert admin.get(REPORTS).json()["blocked"] == []


def test_a_report_can_be_dismissed_and_cannot_be_erased_by_the_teacher(
    signup: Signup, admin: TestClient
) -> None:
    teacher, _ = approved_teacher(signup, admin)
    course_id, lesson_id = published_course(teacher)
    report(enrolled(signup, course_id), lesson_id)
    course_url = f"/api/v1/teacher/courses/{course_id}"

    teacher.post(f"{course_url}/publish", json={"published": False})
    deletion = teacher.delete(course_url)
    assert deletion.json()["error"]["code"] == "course_reported"
    assert teacher.delete(f"/api/v1/teacher/lessons/{lesson_id}").status_code == 204
    [entry] = open_reports(admin)
    assert entry["lesson_id"] is None and entry["lesson_title"]

    assert admin.post(f"{REPORTS}/{entry['id']}", json={"block": False}).status_code == 204

    assert open_reports(admin) == []
    assert teacher.delete(f"{course_url}?confirm=true").status_code == 204
