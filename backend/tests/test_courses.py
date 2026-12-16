from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.modules.users.models import User
from app.samples import load_samples
from tests.conftest import PASSWORD, Signup
from tests.helpers import approved_teacher, child_of

COURSE = {
    "title": "Les fractions",
    "description": "Découvrir les fractions",
    "subject": "math",
    "level": "b7",
    "language": "fr",
}
LESSON = {
    "title": "Qu'est-ce qu'une fraction ?",
    "content": "Une fraction représente une partie d'un tout.",
    "video_url": None,
    "questions": [
        {"prompt": "1/2 + 1/2 ?", "choices": ["1", "2"], "answer": 0, "explanation": "Un tout."},
        {"prompt": "1/4 de 8 ?", "choices": ["4", "2"], "answer": 1, "explanation": "8 / 4."},
    ],
}


def published_course(teacher: TestClient) -> tuple[str, str]:
    course_id = teacher.post("/api/v1/teacher/courses", json=COURSE).json()["id"]
    url = f"/api/v1/teacher/courses/{course_id}"
    lesson_id = teacher.post(f"{url}/lessons", json=LESSON).json()["id"]
    assert teacher.post(f"{url}/publish", json={"published": True}).status_code == 200
    return course_id, lesson_id


def test_publishing_needs_an_approved_profile_and_a_lesson(
    signup: Signup, admin: TestClient
) -> None:
    newcomer = signup("teacher", "new@example.com")
    draft = newcomer.post("/api/v1/teacher/courses", json=COURSE).json()["id"]
    publish = {"published": True}
    refused = newcomer.post(f"/api/v1/teacher/courses/{draft}/publish", json=publish)
    teacher, _ = approved_teacher(signup, admin)
    empty = teacher.post("/api/v1/teacher/courses", json=COURSE).json()["id"]

    assert refused.json()["error"]["code"] == "profile_not_approved"
    response = teacher.post(f"/api/v1/teacher/courses/{empty}/publish", json=publish)
    assert response.json()["error"]["code"] == "course_empty"


def test_drafts_are_invisible_and_owned(
    client: TestClient, signup: Signup, admin: TestClient
) -> None:
    teacher, _ = approved_teacher(signup, admin)
    course_id = teacher.post("/api/v1/teacher/courses", json=COURSE).json()["id"]
    intruder, _ = approved_teacher(signup, admin, "other@example.com")

    assert client.get(f"/api/v1/courses/{course_id}").status_code == 404
    assert client.get("/api/v1/courses").json() == []
    url = f"/api/v1/teacher/courses/{course_id}"
    assert intruder.put(url, json=COURSE).status_code == 404
    assert intruder.post(f"{url}/lessons", json=LESSON).status_code == 404


def test_lessons_are_reserved_to_enrolled_students_and_hide_the_answers(
    signup: Signup, admin: TestClient
) -> None:
    teacher, _ = approved_teacher(signup, admin)
    course_id, lesson_id = published_course(teacher)
    student = signup("student")

    assert student.get(f"/api/v1/lessons/{lesson_id}").status_code == 404
    student.post(f"/api/v1/courses/{course_id}/enroll", json={})
    lesson = student.get(f"/api/v1/lessons/{lesson_id}")

    assert lesson.status_code == 200
    assert "answer" not in lesson.text and "explanation" not in lesson.text


def test_quizzes_are_corrected_and_the_best_score_is_kept(
    signup: Signup, admin: TestClient
) -> None:
    teacher, _ = approved_teacher(signup, admin)
    course_id, lesson_id = published_course(teacher)
    student = signup("student")
    student.post(f"/api/v1/courses/{course_id}/enroll", json={})
    url = f"/api/v1/lessons/{lesson_id}/submit"

    good = student.post(url, json={"answers": [0, 1]}).json()
    student.post(url, json={"answers": [1, 0]})

    assert (good["score"], good["total"]) == (2, 2)
    assert good["corrections"][1] == {"correct": True, "answer": 1, "explanation": "8 / 4."}
    mine = student.get("/api/v1/my/courses").json()[0]
    assert (mine["completed"], mine["lessons"], mine["average"]) == (1, 1, 100)
    assert mine["subject"] == "math"  # sert à choisir la vignette du cours
    report = teacher.get(f"/api/v1/teacher/courses/{course_id}/students").json()
    assert report[0]["average"] == 100


def test_a_parent_enrols_a_child_and_follows_the_progress(
    app: FastAPI, signup: Signup, admin: TestClient
) -> None:
    teacher, _ = approved_teacher(signup, admin)
    course_id, lesson_id = published_course(teacher)
    parent = signup("parent")
    child_id = child_of(parent)

    enrolled = parent.post(f"/api/v1/courses/{course_id}/enroll", json={"student_id": child_id})
    child = TestClient(app)
    login = child.post("/api/v1/auth/login", json={"identifier": "yassine", "password": PASSWORD})
    child.headers["X-CSRF-Token"] = login.json()["csrf_token"]
    child.post(f"/api/v1/lessons/{lesson_id}/submit", json={"answers": [0, 0]})

    assert enrolled.status_code == 204
    followed = parent.get("/api/v1/my/courses").json()
    assert [(c["student_name"], c["average"]) for c in followed] == [("yassine", 50)]
    assert signup("parent", "x@example.com").get("/api/v1/my/courses").json() == []


def test_sample_courses_are_loaded_as_drafts_to_review(
    app: FastAPI, signup: Signup, admin: TestClient
) -> None:
    teacher, _ = approved_teacher(signup, admin)

    with app.state.session_factory() as db:
        owner = db.scalar(select(User).where(User.email == "teacher@example.com"))
        created = load_samples(db, owner)
        assert load_samples(db, owner) == 0

    courses = teacher.get("/api/v1/teacher/courses").json()
    assert created == len(courses) >= 3
    assert {c["status"] for c in courses} == {"draft"}
    assert "ar" in {c["language"] for c in courses}


def test_a_suspended_teachers_lessons_are_closed(signup: Signup, admin: TestClient) -> None:
    teacher, teacher_id = approved_teacher(signup, admin)
    course_id, lesson_id = published_course(teacher)
    student = signup("student")
    student.post(f"/api/v1/courses/{course_id}/enroll", json={})

    admin.patch(f"/api/v1/admin/users/{teacher_id}", json={"is_active": False})

    assert student.get(f"/api/v1/lessons/{lesson_id}").status_code == 404
