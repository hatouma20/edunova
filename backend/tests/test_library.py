"""Bibliothèque de cours de départ, à l'usage des enseignants."""

from fastapi.testclient import TestClient

from app.samples import SAMPLES
from tests.conftest import Signup
from tests.test_courses import approved_teacher

LIBRARY = "/api/v1/teacher/library"


def test_a_teacher_adds_one_course_with_its_homework_as_drafts(
    signup: Signup, admin: TestClient
) -> None:
    teacher, _ = approved_teacher(signup, admin)
    offered = teacher.get(LIBRARY).json()
    title = offered[0]["title"]

    added = teacher.post(LIBRARY, json={"title": title})

    assert len(offered) == len(SAMPLES)
    assert {item["course_id"] for item in offered} == {None}
    assert offered[0]["level"] == "b1"  # rangés du primaire au baccalauréat
    assert added.status_code == 201
    course_id = added.json()["course_id"]
    [course] = teacher.get("/api/v1/teacher/courses").json()
    assert (course["id"], course["title"], course["status"]) == (course_id, title, "draft")
    assert len(course["lessons"]) == offered[0]["lessons"]
    [homework] = teacher.get(f"/api/v1/teacher/courses/{course_id}/assessments").json()
    assert homework["status"] == "draft"
    assert teacher.get(LIBRARY).json()[0]["course_id"] == course_id


def test_a_course_is_added_once_per_teacher(signup: Signup, admin: TestClient) -> None:
    teacher, _ = approved_teacher(signup, admin)
    title = SAMPLES[0]["title"]
    teacher.post(LIBRARY, json={"title": title})

    again = teacher.post(LIBRARY, json={"title": title})
    unknown = teacher.post(LIBRARY, json={"title": "Inconnu"})
    colleague = signup("teacher", "collegue@example.com")

    assert (again.status_code, again.json()["error"]["code"]) == (409, "already_added")
    assert unknown.status_code == 404
    assert {item["course_id"] for item in colleague.get(LIBRARY).json()} == {None}


def test_only_teachers_browse_the_library(client: TestClient, signup: Signup) -> None:
    assert client.get(LIBRARY).status_code == 401
    assert signup("student").get(LIBRARY).status_code == 403
    assert signup("parent").post(LIBRARY, json={"title": "x"}).status_code == 403
