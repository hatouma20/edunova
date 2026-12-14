"""Points et badges, calculés à partir du travail enregistré."""

from typing import Any

from fastapi import FastAPI
from fastapi.testclient import TestClient

from tests.conftest import PASSWORD, Signup
from tests.helpers import approved_teacher, child_of
from tests.test_assessments import Room
from tests.test_courses import LESSON, published_course


def rewards(user: TestClient) -> list[dict[str, Any]]:
    response = user.get("/api/v1/my/rewards")
    assert response.status_code == 200, response.text
    return list(response.json())


def badges(entry: dict[str, Any]) -> dict[str, tuple[int, int]]:
    return {badge["code"]: (badge["value"], badge["target"]) for badge in entry["badges"]}


def test_a_new_student_has_nothing_yet(signup: Signup) -> None:
    [entry] = rewards(signup("student"))

    assert entry["points"] == 0
    assert badges(entry) == {
        "first_quiz": (0, 1),
        "ten_quizzes": (0, 10),
        "perfect": (0, 5),
        "explorer": (0, 3),
        "diligent": (0, 5),
        "graduate": (0, 1),
    }


def test_quizzes_and_certificates_earn_points_once(signup: Signup, admin: TestClient) -> None:
    teacher, _ = approved_teacher(signup, admin)
    course_id, first = published_course(teacher)
    url = f"/api/v1/teacher/courses/{course_id}/lessons"
    second = teacher.post(url, json=LESSON).json()["id"]
    student = signup("student")
    student.post(f"/api/v1/courses/{course_id}/enroll", json={})

    for _ in range(3):  # refaire un quiz ne rapporte rien de plus
        student.post(f"/api/v1/lessons/{first}/submit", json={"answers": [0, 1]})
    [entry] = rewards(student)
    assert entry["points"] == 15  # réussi 10, sans faute 5

    student.post(f"/api/v1/lessons/{second}/submit", json={"answers": [1, 0]})  # raté
    [entry] = rewards(student)
    assert entry["points"] == 15 + 50  # rien pour le quiz ; 50 % de moyenne : attestation

    student.post(f"/api/v1/lessons/{second}/submit", json={"answers": [0, 0]})  # à moitié
    [entry] = rewards(student)
    assert entry["points"] == 15 + 10 + 50  # et l'attestation
    assert badges(entry)["first_quiz"] == (1, 1)  # la valeur affichée ne dépasse pas l'objectif
    assert badges(entry)["ten_quizzes"] == (2, 10)
    assert badges(entry)["perfect"] == (1, 5)
    assert badges(entry)["explorer"] == (1, 3)
    assert badges(entry)["graduate"] == (1, 1)


def test_only_a_homework_with_an_answer_counts(signup: Signup, admin: TestClient) -> None:
    room = Room(signup, admin)
    room.student.post(f"{room.take}/submit", json={"answers": [None, None]})
    assert rewards(room.student)[0]["points"] == 0

    other = signup("student", "other@example.com")
    other.post(f"/api/v1/courses/{room.course_id}/enroll", json={})
    other.post(f"{room.take}/submit", json={"answers": [0, None]})

    [entry] = rewards(other)
    assert entry["points"] == 10
    assert badges(entry)["diligent"] == (1, 5)


def test_a_parent_sees_each_child_and_nobody_else(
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
    child.post(f"/api/v1/lessons/{lesson_id}/submit", json={"answers": [0, 1]})
    signup("student")  # un autre élève, qui ne doit pas apparaître

    [entry] = rewards(parent)

    assert (entry["student_id"], entry["points"]) == (child_id, 15 + 50)
    assert teacher.get("/api/v1/my/rewards").status_code == 403
    assert client.get("/api/v1/my/rewards").status_code == 401
