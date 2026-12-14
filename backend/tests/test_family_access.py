"""Le parent lit ce que suit son enfant ; chacun télécharge ses données."""

import json
from typing import Any

from fastapi.testclient import TestClient

from app.core.db import Base
from tests.conftest import PASSWORD, Signup
from tests.helpers import approved_teacher, child_of
from tests.test_courses import published_course


def test_a_parent_reads_and_reports_what_their_child_follows(
    signup: Signup, admin: TestClient
) -> None:
    teacher, _ = approved_teacher(signup, admin)
    course_id, lesson_id = published_course(teacher)
    parent = signup("parent")
    child_id = child_of(parent)
    stranger = signup("parent", "other@example.com")
    child_of(stranger, "autre")
    url = f"/api/v1/lessons/{lesson_id}"

    assert parent.get(url).status_code == 404  # l'enfant n'est pas encore inscrit
    enrol = {"student_id": child_id}
    assert parent.post(f"/api/v1/courses/{course_id}/enroll", json=enrol).status_code == 204

    assert parent.get(url).status_code == 200
    assert stranger.get(url).status_code == 404
    report = parent.post(f"{url}/report", json={"reason": "Contenu inadapté."})
    assert report.status_code == 204
    [entry] = admin.get("/api/v1/admin/reports").json()["open"]
    assert entry["reporter_role"] == "parent"


def export_of(client: TestClient, path: str = "/api/v1/auth/export") -> dict[str, Any]:
    response = client.get(path)
    assert response.status_code == 200, response.text
    assert "attachment" in response.headers["content-disposition"]
    assert response.headers["cache-control"] == "no-store"
    return dict(response.json())


def test_each_person_downloads_their_own_data_and_no_secret(
    signup: Signup, admin: TestClient
) -> None:
    teacher, _ = approved_teacher(signup, admin)
    course_id, lesson_id = published_course(teacher)
    student = signup("student")
    student.post(f"/api/v1/courses/{course_id}/enroll", json={})
    student.post(f"/api/v1/lessons/{lesson_id}/submit", json={"answers": [0, 1]})
    signup("parent", "stranger@example.com")

    data = export_of(student)

    assert data["account"]["email"] == "student@example.com"
    assert data["followed_courses"] == [{"id": course_id, "title": "Les fractions"}]
    assert data["lesson_results"][0]["score"] == 2
    linked = {
        table.name
        for table in Base.metadata.sorted_tables
        for key in table.foreign_keys
        if key.column.table.name == "users"
    }
    assert linked - set(data) == {"auth_sessions"}  # toute nouvelle table liée sera exportée
    text = json.dumps(data)
    for secret in (PASSWORD, "password_hash", "argon2", "token_hash", "csrf_token"):
        assert secret not in text
    assert "stranger@example.com" not in text and "teacher@example.com" not in text

    mine = export_of(teacher)
    assert mine["courses"][0]["title"] == "Les fractions"
    assert mine["lessons"][0]["title"] and mine["questions"]
    assert "student@example.com" not in json.dumps(mine)


def test_a_parent_downloads_the_data_of_their_own_child_only(signup: Signup) -> None:
    parent = signup("parent")
    child_id = child_of(parent)
    url = f"/api/v1/family/children/{child_id}/export"

    assert export_of(parent, url)["account"]["username"] == "yassine"
    assert signup("parent", "other@example.com").get(url).status_code == 404
