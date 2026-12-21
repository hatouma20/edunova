"""Visio hébergée avec jeton : seuls les liens signés par EduNova ouvrent une salle."""

import base64
import hashlib
import hmac
import json

from fastapi import FastAPI

from app.core.meeting import make_token
from tests.conftest import Signup
from tests.test_class_sessions import Class, body

SECRET = "secret-de-test-assez-long-pour-hs256"
BASE = "https://visio.test"


def claims(link: str) -> dict[str, object]:
    assert "?jwt=" in link
    head, payload, signature = link.split("?jwt=")[1].split(".")
    expected = hmac.new(SECRET.encode(), f"{head}.{payload}".encode(), hashlib.sha256).digest()
    assert base64.urlsafe_b64decode(signature + "==") == expected
    return json.loads(base64.urlsafe_b64decode(payload + "=="))  # type: ignore[no-any-return]


def test_token_is_standard_hs256() -> None:
    token = make_token(
        app_id="edunova", secret=SECRET, domain="meet.jitsi", room="salle", name="A", moderator=True
    )
    head, payload, _ = token.split(".")
    assert json.loads(base64.urlsafe_b64decode(head + "==")) == {"alg": "HS256", "typ": "JWT"}
    data = json.loads(base64.urlsafe_b64decode(payload + "=="))
    assert data["room"] == "salle" and data["sub"] == "meet.jitsi" and data["aud"] == "edunova"
    assert data["context"]["user"]["moderator"] is True


def test_session_links_are_signed(signup: Signup, admin, app: FastAPI, tmp_path) -> None:  # type: ignore[no-untyped-def]
    app.state.settings.meeting_base_url = BASE
    app.state.settings.jitsi_jwt_secret = SECRET
    flow = Class(signup, admin, app, tmp_path)
    created = flow.create(hours=0.2)
    teacher_claims = claims(created["meeting_url"])
    room = created["meeting_url"].split("?")[0].rsplit("/", 1)[-1].lower()
    assert teacher_claims["room"] == room
    assert teacher_claims["context"]["user"]["moderator"] is True  # type: ignore[index]

    listed = flow.student.get(f"/api/v1/courses/{flow.course_id}/sessions").json()
    student_claims = claims(listed[0]["meeting_url"])
    assert student_claims["room"] == room
    assert student_claims["context"]["user"]["moderator"] is False  # type: ignore[index]
    # Le nom en base reste celui sans jeton : la réception de l'enregistrement retrouve la salle.
    plain = {"meeting_url": f"{BASE}/{room}"}
    assert flow.record(plain) == 204


def test_links_stay_plain_without_secret_or_for_other_servers(
    signup: Signup,
    admin,
    app: FastAPI,
    tmp_path,  # type: ignore[no-untyped-def]
) -> None:
    app.state.settings.meeting_base_url = BASE
    flow = Class(signup, admin, app, tmp_path)
    assert "jwt" not in flow.create(hours=0.2)["meeting_url"]
    app.state.settings.jitsi_jwt_secret = SECRET
    app.state.settings.meeting_base_url = "https://autre.test"  # lien d'un autre serveur
    listed = flow.teacher.get(flow.url).json()
    assert "jwt" not in listed[0]["meeting_url"]
    assert body()["title"]
