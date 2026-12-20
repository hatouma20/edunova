"""Attestations de fin de cours."""

from fastapi import FastAPI
from fastapi.testclient import TestClient

from tests.conftest import PASSWORD, Signup
from tests.helpers import approved_teacher, child_of
from tests.test_courses import COURSE, LESSON, published_course

PASS, FAIL = {"answers": [0, 1]}, {"answers": [1, 0]}


def enrolled(signup: Signup, course_id: str, email: str = "student@example.com") -> TestClient:
    student = signup("student", email)
    assert student.post(f"/api/v1/courses/{course_id}/enroll", json={}).status_code == 204
    return student


def certificates(user: TestClient) -> list[dict[str, str]]:
    response = user.get("/api/v1/my/certificates")
    assert response.status_code == 200, response.text
    return list(response.json())


def test_passing_every_quiz_earns_one_certificate(signup: Signup, admin: TestClient) -> None:
    teacher, _ = approved_teacher(signup, admin)
    course_id, first = published_course(teacher)
    url = f"/api/v1/teacher/courses/{course_id}/lessons"
    second = teacher.post(url, json=LESSON).json()["id"]
    teacher.post(url, json={**LESSON, "questions": []})  # sans quiz : ne compte pas
    student = enrolled(signup, course_id)

    student.post(f"/api/v1/lessons/{first}/submit", json=PASS)
    assert certificates(student) == []
    student.post(f"/api/v1/lessons/{second}/submit", json=PASS)
    student.post(f"/api/v1/lessons/{second}/submit", json=PASS)

    [certificate] = certificates(student)
    assert certificate["course_title"] == COURSE["title"]
    assert certificate["student_name"] == "Test student"
    assert certificate["teacher_name"] == "Test teacher"
    assert student.get(f"/api/v1/certificates/{certificate['id']}").json() == certificate


def test_an_average_below_half_is_not_enough(signup: Signup, admin: TestClient) -> None:
    teacher, _ = approved_teacher(signup, admin)
    course_id, lesson_id = published_course(teacher)
    student = enrolled(signup, course_id)

    student.post(f"/api/v1/lessons/{lesson_id}/submit", json=FAIL)
    assert certificates(student) == []

    student.post(f"/api/v1/lessons/{lesson_id}/submit", json={"answers": [0, 0]})
    assert len(certificates(student)) == 1


def test_a_certificate_is_seen_only_by_the_family(
    app: FastAPI, client: TestClient, signup: Signup, admin: TestClient
) -> None:
    teacher, _ = approved_teacher(signup, admin)
    course_id, lesson_id = published_course(teacher)
    parent = signup("parent")
    child_id = child_of(parent)
    parent.post(f"/api/v1/courses/{course_id}/enroll", json={"student_id": child_id})
    child = TestClient(app)
    login = child.post("/api/v1/auth/login", json={"identifier": "yassine", "password": PASSWORD})
    child.headers["X-CSRF-Token"] = login.json()["csrf_token"]
    child.post(f"/api/v1/lessons/{lesson_id}/submit", json=PASS)

    [certificate] = certificates(parent)
    url = f"/api/v1/certificates/{certificate['id']}"

    assert child.get(url).status_code == parent.get(url).status_code == 200
    assert admin.get(url).status_code == 200
    stranger = signup("student", "other@example.com")
    assert stranger.get(url).status_code == 404
    assert teacher.get(url).status_code == 404
    assert client.get(url).status_code == 401
    assert certificates(stranger) == []


def test_a_certificate_survives_changes_to_its_course(signup: Signup, admin: TestClient) -> None:
    teacher, _ = approved_teacher(signup, admin)
    course_id, lesson_id = published_course(teacher)
    student = enrolled(signup, course_id)
    student.post(f"/api/v1/lessons/{lesson_id}/submit", json=PASS)

    url = f"/api/v1/teacher/courses/{course_id}"
    teacher.put(url, json={**COURSE, "title": "Un autre titre"})
    teacher.post(f"{url}/publish", json={"published": False})
    assert teacher.delete(f"{url}?confirm=true").status_code == 204

    assert [item["course_title"] for item in certificates(student)] == [COURSE["title"]]
