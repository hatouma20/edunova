import re
import smtplib
from datetime import UTC, datetime, timedelta

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import update

from app.core import mail
from app.core.config import Settings
from app.modules.users.models import PasswordReset
from tests.conftest import PASSWORD, Signup

ASK = "/api/v1/auth/password-reset"
CONFIRM = "/api/v1/auth/password-reset/confirm"
NEW = "Un-autre-secret-2"
MAIL = {
    "smtp_host": "smtp.example.com",
    "smtp_from": "EduNova <no-reply@edunova.example>",
    "public_url": "https://edunova.example/",
}


@pytest.fixture
def outbox(app: FastAPI, monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, str, str]]:
    app.state.settings = app.state.settings.model_copy(update=MAIL)
    sent: list[tuple[str, str, str]] = []
    monkeypatch.setattr(mail, "send", lambda _settings, *message: sent.append(message))
    return sent


def token_in(body: str) -> str:
    found = re.search(r"https://edunova\.example/reset-password#token=([\w-]+)", body)
    assert found, body
    return found.group(1)


def login(client: TestClient, password: str, identifier: str = "parent@example.com") -> int:
    body = {"identifier": identifier, "password": password}
    return client.post("/api/v1/auth/login", json=body).status_code


def test_without_a_mail_server_the_feature_does_not_exist(client: TestClient) -> None:
    assert client.get(ASK).json() == {"enabled": False}
    assert client.post(ASK, json={"email": "parent@example.com"}).status_code == 404


def test_the_link_sets_a_new_password_once_and_closes_sessions(
    signup: Signup, client: TestClient, outbox: list[tuple[str, str, str]]
) -> None:
    parent = signup("parent", locale="ar")
    assert client.get(ASK).json() == {"enabled": True}

    assert client.post(ASK, json={"email": "Parent@Example.com"}).status_code == 202

    [(to, subject, body)] = outbox
    assert to == "parent@example.com"
    assert "EduNova" in subject and "كلمة" in subject
    token = token_in(body)
    answer = client.post(CONFIRM, json={"token": token, "new_password": NEW})
    assert answer.status_code == 204
    assert parent.get("/api/v1/auth/me").status_code == 401
    assert login(client, PASSWORD) == 401
    assert login(client, NEW) == 200
    again = client.post(CONFIRM, json={"token": token, "new_password": PASSWORD})
    assert again.json()["error"]["code"] == "reset_link_invalid"


def test_an_unknown_address_gets_the_same_answer_and_no_mail(
    signup: Signup, admin: TestClient, client: TestClient, outbox: list[tuple[str, str, str]]
) -> None:
    signup("parent")

    known = client.post(ASK, json={"email": "parent@example.com"})
    unknown = client.post(ASK, json={"email": "personne@example.com"})
    # Un administrateur se dépanne sur le serveur : sa boîte mail ne suffit pas.
    boss = client.post(ASK, json={"email": "admin@example.com"})

    assert known.status_code == unknown.status_code == boss.status_code == 202
    assert known.content == unknown.content == boss.content
    assert [message[0] for message in outbox] == ["parent@example.com"]


def test_only_the_latest_link_works_and_it_expires(
    app: FastAPI, signup: Signup, client: TestClient, outbox: list[tuple[str, str, str]]
) -> None:
    signup("parent")
    client.post(ASK, json={"email": "parent@example.com"})
    client.post(ASK, json={"email": "parent@example.com"})
    first, second = (token_in(message[2]) for message in outbox)

    assert client.post(CONFIRM, json={"token": first, "new_password": NEW}).status_code == 400
    with app.state.session_factory() as db:
        db.execute(
            update(PasswordReset).values(expires_at=datetime.now(UTC) - timedelta(seconds=1))
        )
        db.commit()
    assert client.post(CONFIRM, json={"token": second, "new_password": NEW}).status_code == 400
    assert login(client, PASSWORD) == 200


def test_changing_the_password_cancels_a_pending_link(
    signup: Signup, client: TestClient, outbox: list[tuple[str, str, str]]
) -> None:
    parent = signup("parent")
    client.post(ASK, json={"email": "parent@example.com"})
    change = {"current_password": PASSWORD, "new_password": NEW}
    assert parent.post("/api/v1/auth/password", json=change).status_code == 204

    body = {"token": token_in(outbox[0][2]), "new_password": PASSWORD}

    assert client.post(CONFIRM, json=body).status_code == 400


def test_requests_are_limited_per_address(
    signup: Signup, client: TestClient, outbox: list[tuple[str, str, str]]
) -> None:
    signup("parent")
    answers = [client.post(ASK, json={"email": "parent@example.com"}).status_code for _ in range(4)]

    assert answers == [202, 202, 202, 429]
    assert len(outbox) == 3


def test_a_mail_server_failure_reveals_nothing(
    signup: Signup,
    client: TestClient,
    outbox: list[tuple[str, str, str]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    signup("parent")

    def fail(*_: object) -> None:
        raise smtplib.SMTPException("no route")

    monkeypatch.setattr(mail, "send", fail)

    assert client.post(ASK, json={"email": "parent@example.com"}).status_code == 202


def test_mail_is_encrypted_before_the_password_is_sent(monkeypatch: pytest.MonkeyPatch) -> None:
    steps: list[str] = []

    class Server:
        def __init__(self, host: str, port: int, timeout: int) -> None:
            steps.append(f"connect {host}:{port}")

        def __enter__(self) -> "Server":
            return self

        def __exit__(self, *_: object) -> None:
            return None

        def starttls(self, context: object) -> None:
            steps.append("starttls")

        def login(self, user: str, password: str) -> None:
            steps.append(f"login {user}")

        def send_message(self, message: object) -> None:
            steps.append("send")

    monkeypatch.setattr(smtplib, "SMTP", Server)
    settings = Settings(**MAIL, smtp_user="bot", smtp_password="secret")

    mail.send(settings, "parent@example.com", "Sujet", "Texte")

    assert steps == ["connect smtp.example.com:587", "starttls", "login bot", "send"]
