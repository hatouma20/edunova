import re
from datetime import UTC, datetime, timedelta

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import update

from app.modules.users.models import EmailVerification
from tests.conftest import PASSWORD, Signup

SEND = "/api/v1/auth/email/verification"
VERIFY = "/api/v1/auth/email/verify"
CHANGE = "/api/v1/auth/email"
Outbox = list[tuple[str, str, str]]


def token_in(body: str) -> str:
    found = re.search(r"https://edunova\.example/verify-email#token=([\w-]+)", body)
    assert found, body
    return found.group(1)


def verified(client: TestClient) -> bool:
    return bool(client.get("/api/v1/auth/me").json()["user"]["email_verified"])


def test_registration_sends_a_link_that_only_the_account_can_use(
    signup: Signup, client: TestClient, outbox: Outbox
) -> None:
    parent = signup("parent", locale="fr")
    [(to, subject, body)] = outbox
    assert to == "parent@example.com"
    assert "adresse" in subject
    token = token_in(body)
    assert not verified(parent)

    # Le destinataire d'une adresse mal saisie n'a pas le mot de passe du compte.
    assert client.post(VERIFY, json={"token": token}).status_code == 401
    stranger = signup("teacher")
    assert stranger.post(VERIFY, json={"token": token}).status_code == 400

    assert parent.post(VERIFY, json={"token": token}).status_code == 204
    assert verified(parent)
    assert parent.post(VERIFY, json={"token": token}).status_code == 400


def test_a_new_link_can_be_asked_and_it_expires(
    app: FastAPI, signup: Signup, outbox: Outbox
) -> None:
    parent = signup("parent")

    assert parent.post(SEND).status_code == 202
    old, new = (token_in(message[2]) for message in outbox)
    assert parent.post(VERIFY, json={"token": old}).status_code == 400
    with app.state.session_factory() as db:
        past = datetime.now(UTC) - timedelta(seconds=1)
        db.execute(update(EmailVerification).values(expires_at=past))
        db.commit()
    assert parent.post(VERIFY, json={"token": new}).status_code == 400
    assert [parent.post(SEND).status_code for _ in range(3)] == [202, 202, 429]


def test_a_reset_link_only_goes_to_a_verified_address(
    signup: Signup, client: TestClient, outbox: Outbox
) -> None:
    parent = signup("parent")
    outbox.clear()
    ask = {"email": "parent@example.com"}

    assert client.post("/api/v1/auth/password-reset", json=ask).status_code == 202
    assert outbox == []

    parent.post(SEND)
    parent.post(VERIFY, json={"token": token_in(outbox[0][2])})
    client.post("/api/v1/auth/password-reset", json=ask)
    assert "reset-password" in outbox[-1][2]


def test_a_wrong_address_can_be_corrected_with_the_password(
    signup: Signup, client: TestClient, outbox: Outbox
) -> None:
    parent = signup("parent")
    parent.post(VERIFY, json={"token": token_in(outbox[0][2])})
    client.post("/api/v1/auth/password-reset", json={"email": "parent@example.com"})
    reset = re.search(r"#token=([\w-]+)", outbox[-1][2])
    assert reset

    wrong = parent.post(CHANGE, json={"email": "new@example.com", "password": "x" * 12})
    assert wrong.status_code == 403
    answer = parent.post(CHANGE, json={"email": "New@Example.com", "password": PASSWORD})

    assert answer.status_code == 204
    assert parent.get("/api/v1/auth/me").json()["user"]["email"] == "new@example.com"
    assert not verified(parent)
    assert outbox[-1][0] == "new@example.com"
    # Le lien envoyé à l'ancienne adresse ne vaut plus rien.
    body = {"token": reset.group(1), "new_password": "Un-autre-secret-2"}
    assert client.post("/api/v1/auth/password-reset/confirm", json=body).status_code == 400


def test_an_address_already_used_is_refused(signup: Signup, outbox: Outbox) -> None:
    signup("teacher")
    parent = signup("parent")

    answer = parent.post(CHANGE, json={"email": "teacher@example.com", "password": PASSWORD})

    assert answer.json()["error"]["code"] == "identifier_taken"


def test_a_child_account_has_no_address_to_manage(signup: Signup, client: TestClient) -> None:
    from tests.helpers import child_of

    child_of(signup("parent"))
    login = {"identifier": "yassine", "password": PASSWORD}
    session = client.post("/api/v1/auth/login", json=login).json()
    client.headers["X-CSRF-Token"] = session["csrf_token"]

    body = {"email": "child@example.com", "password": PASSWORD}
    assert client.post(CHANGE, json=body).status_code == 403


def test_without_a_mail_server_nothing_is_sent_but_the_address_can_change(signup: Signup) -> None:
    parent = signup("parent")

    assert parent.post(SEND).status_code == 404
    body = {"email": "new@example.com", "password": PASSWORD}
    assert parent.post(CHANGE, json=body).status_code == 204
