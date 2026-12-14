from datetime import date, timedelta

from fastapi import FastAPI
from fastapi.testclient import TestClient

from tests.conftest import PASSWORD, Signup

REGISTER = "/api/v1/auth/register"
LOGIN = "/api/v1/auth/login"
ME = "/api/v1/auth/me"


def payload(**changes: object) -> dict[str, object]:
    base = {
        "role": "parent",
        "full_name": "Amal",
        "email": "amal@example.com",
        "password": PASSWORD,
    }
    return {**base, **changes}


def test_register_signs_in_with_a_protected_cookie(client: TestClient) -> None:
    response = client.post(REGISTER, json=payload(email="Amal@Example.com"))

    assert response.status_code == 201
    assert response.json()["user"]["email"] == "amal@example.com"
    assert not any(secret in response.text for secret in (PASSWORD, "password_hash", "argon2"))
    cookie = response.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie
    assert client.get(ME).json()["user"]["role"] == "parent"


def test_email_can_only_be_registered_once(client: TestClient) -> None:
    client.post(REGISTER, json=payload())

    response = client.post(REGISTER, json=payload(email="AMAL@example.com"))

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "identifier_taken"


def test_nobody_can_register_as_administrator(client: TestClient) -> None:
    assert client.post(REGISTER, json=payload(role="admin")).status_code == 422


def test_weak_password_is_refused_without_being_echoed(client: TestClient) -> None:
    response = client.post(REGISTER, json=payload(password="court"))

    assert response.status_code == 422
    assert response.json()["error"]["fields"] == ["password"]
    assert "court" not in response.text


def test_minor_student_cannot_register_alone(client: TestClient) -> None:
    minor = (date.today() - timedelta(days=12 * 365)).isoformat()

    response = client.post(REGISTER, json=payload(role="student", birth_date=minor))

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "parent_required"


def test_student_must_give_a_birth_date(client: TestClient) -> None:
    response = client.post(REGISTER, json=payload(role="student"))

    assert response.json()["error"]["code"] == "birth_date_required"


def test_login_checks_the_password(client: TestClient, signup: Signup) -> None:
    signup("parent")

    wrong = client.post(LOGIN, json={"identifier": "parent@example.com", "password": "x" * 12})
    unknown = client.post(LOGIN, json={"identifier": "nobody@example.com", "password": PASSWORD})
    right = client.post(LOGIN, json={"identifier": "PARENT@example.com", "password": PASSWORD})

    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()
    assert right.status_code == 200


def test_repeated_failures_are_rate_limited(client: TestClient, signup: Signup) -> None:
    signup("parent")
    attempt = {"identifier": "parent@example.com", "password": "x" * 12}
    for _ in range(5):
        assert client.post(LOGIN, json=attempt).status_code == 401

    response = client.post(LOGIN, json={**attempt, "password": PASSWORD})

    assert response.status_code == 429


def test_me_requires_a_session(client: TestClient) -> None:
    assert client.get(ME).status_code == 401


def test_changing_data_requires_the_csrf_token(signup: Signup) -> None:
    user = signup("parent")
    token = user.headers.pop("X-CSRF-Token")

    assert user.patch(ME, json={"full_name": "Pirate"}).status_code == 403
    user.headers["X-CSRF-Token"] = token
    assert user.patch(ME, json={"full_name": "Nouveau", "locale": "ar"}).status_code == 200
    assert user.get(ME).json()["user"]["locale"] == "ar"


def test_logout_ends_the_session_on_the_server(app: FastAPI, signup: Signup) -> None:
    user = signup("parent")
    stolen = dict(user.cookies)

    assert user.post("/api/v1/auth/logout").status_code == 204
    assert TestClient(app, cookies=stolen).get(ME).status_code == 401


def test_password_change_closes_the_other_sessions(app: FastAPI, signup: Signup) -> None:
    user = signup("parent")
    other = TestClient(app)
    other.post(LOGIN, json={"identifier": "parent@example.com", "password": PASSWORD})

    response = user.post(
        "/api/v1/auth/password",
        json={"current_password": PASSWORD, "new_password": "Un-autre-secret-42"},
    )

    assert response.status_code == 204
    assert other.get(ME).status_code == 401
    assert user.get(ME).status_code == 200
