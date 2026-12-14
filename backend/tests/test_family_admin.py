from datetime import date, timedelta

from fastapi import FastAPI
from fastapi.testclient import TestClient

from tests.conftest import PASSWORD, Signup

CHILDREN = "/api/v1/family/children"
LOGIN = "/api/v1/auth/login"


def child(**changes: object) -> dict[str, object]:
    birth = (date.today() - timedelta(days=12 * 365)).isoformat()
    base = {
        "full_name": "Yassine",
        "username": "yassine",
        "password": PASSWORD,
        "birth_date": birth,
    }
    return {**base, **changes}


def test_parent_creates_a_child_who_can_sign_in(app: FastAPI, signup: Signup) -> None:
    parent = signup("parent")

    created = parent.post(CHILDREN, json=child())
    signed_in = TestClient(app).post(LOGIN, json={"identifier": "Yassine", "password": PASSWORD})

    assert created.status_code == 201
    assert signed_in.json()["user"]["role"] == "student"
    assert signed_in.json()["user"]["is_minor"] is True


def test_a_parent_only_sees_and_manages_their_own_children(signup: Signup) -> None:
    parent = signup("parent")
    child_id = parent.post(CHILDREN, json=child()).json()["id"]
    stranger = signup("parent", "other@example.com")

    assert [c["id"] for c in parent.get(CHILDREN).json()] == [child_id]
    assert stranger.get(CHILDREN).json() == []
    reset = stranger.post(
        f"{CHILDREN}/{child_id}/password", json={"new_password": "Pirate-secret-1"}
    )
    assert reset.status_code == 404


def test_only_parents_create_children(signup: Signup) -> None:
    assert signup("teacher").post(CHILDREN, json=child()).status_code == 403


def test_administration_is_reserved_to_administrators(signup: Signup, admin: TestClient) -> None:
    teacher = signup("teacher")

    assert teacher.get("/api/v1/admin/users").status_code == 403
    listed = admin.get("/api/v1/admin/users", params={"role": "teacher"}).json()
    assert listed["total"] == 1
    assert listed["items"][0]["email"] == "teacher@example.com"


def test_suspending_an_account_ends_its_sessions(signup: Signup, admin: TestClient) -> None:
    teacher = signup("teacher")
    teacher_id = teacher.get("/api/v1/auth/me").json()["user"]["id"]

    response = admin.patch(f"/api/v1/admin/users/{teacher_id}", json={"is_active": False})

    assert response.status_code == 200
    assert teacher.get("/api/v1/auth/me").status_code == 401
    login = teacher.post(LOGIN, json={"identifier": "teacher@example.com", "password": PASSWORD})
    assert login.status_code == 401
