from datetime import date, timedelta

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import cli
from app.modules.users.models import User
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


def user_id(client: TestClient) -> str:
    return str(client.get("/api/v1/auth/me").json()["user"]["id"])


def test_an_admin_gives_a_temporary_password(
    app: FastAPI, signup: Signup, admin: TestClient
) -> None:
    teacher = signup("teacher")

    response = admin.post(f"/api/v1/admin/users/{user_id(teacher)}/password")

    assert response.status_code == 200, response.text
    temporary = response.json()["password"]
    assert len(temporary) >= 12
    assert teacher.get("/api/v1/auth/me").status_code == 401  # les sessions ouvertes sont fermées
    again = TestClient(app)
    credentials = {"identifier": "teacher@example.com", "password": PASSWORD}
    assert again.post(LOGIN, json=credentials).status_code == 401
    assert again.post(LOGIN, json={**credentials, "password": temporary}).status_code == 200


def test_temporary_passwords_respect_the_admin_hierarchy(
    app: FastAPI, signup: Signup, admin: TestClient
) -> None:
    teacher = signup("teacher")
    helper = signup("parent", "helper@example.com")
    with app.state.session_factory() as db:
        db.query(User).filter(User.email == "helper@example.com").update({"role": "admin"})
        db.commit()
    boss = f"/api/v1/admin/users/{user_id(admin)}/password"

    assert teacher.post(f"/api/v1/admin/users/{user_id(helper)}/password").status_code == 403
    assert helper.post(boss).status_code == 403  # un admin ne touche pas au super administrateur
    assert admin.post(boss).status_code == 403  # pour soi : « Mon compte »
    assert helper.post(f"/api/v1/admin/users/{user_id(teacher)}/password").status_code == 200


def test_the_server_command_recovers_a_locked_out_admin(
    app: FastAPI, admin: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    engine = app.state.session_factory.kw["bind"]
    monkeypatch.setattr(cli, "build_engine", lambda _: engine)
    monkeypatch.setattr(cli.getpass, "getpass", lambda _: "Nouveau-secret-2026")
    monkeypatch.setattr("sys.argv", ["edunova", "reset-password", "Admin@Example.com"])

    assert cli.main() == 0

    assert admin.get("/api/v1/auth/me").status_code == 401
    credentials = {"identifier": "admin@example.com", "password": "Nouveau-secret-2026"}
    assert TestClient(app).post(LOGIN, json=credentials).status_code == 200
    monkeypatch.setattr("sys.argv", ["edunova", "reset-password", "nobody@example.com"])
    assert cli.main() == 1


def test_a_temporary_password_only_serves_to_choose_a_new_one(
    app: FastAPI, signup: Signup, admin: TestClient
) -> None:
    teacher_id = user_id(signup("teacher"))
    temporary = admin.post(f"/api/v1/admin/users/{teacher_id}/password").json()["password"]
    client = TestClient(app)
    signed_in = client.post(
        LOGIN, json={"identifier": "teacher@example.com", "password": temporary}
    ).json()
    client.headers["X-CSRF-Token"] = signed_in["csrf_token"]

    assert signed_in["user"]["must_change_password"] is True
    blocked = client.get("/api/v1/teacher/courses")
    assert (blocked.status_code, blocked.json()["error"]["code"]) == (
        403,
        "password_change_required",
    )
    same = {"current_password": temporary, "new_password": temporary}
    assert client.post("/api/v1/auth/password", json=same).json()["error"]["code"] == (
        "password_unchanged"
    )

    chosen = {"current_password": temporary, "new_password": "Mon-nouveau-secret-1"}
    assert client.post("/api/v1/auth/password", json=chosen).status_code == 204

    assert client.get("/api/v1/auth/me").json()["user"]["must_change_password"] is False
    assert client.get("/api/v1/teacher/courses").status_code == 200
