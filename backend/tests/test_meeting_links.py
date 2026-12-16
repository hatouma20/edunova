"""Lien de visio et lien d'enregistrement collés par l'enseignant sur une séance en ligne."""

import re

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import text

from tests.conftest import Signup
from tests.helpers import approved_teacher, slot_payload

SLOTS = "/api/v1/teacher/slots"
BOOKINGS = "/api/v1/bookings"
MEET = "https://meet.example.org/abc-defg-hij"
RECORDING = "https://videos.example.org/enregistrement-42"


def confirmed_lesson(teacher: TestClient, student: TestClient) -> tuple[str, str]:
    slot_id = teacher.post(SLOTS, json=slot_payload()).json()["id"]
    booking_id = student.post(BOOKINGS, json={"slot_id": slot_id}).json()["id"]
    assert teacher.post(f"{BOOKINGS}/{booking_id}/confirm").status_code == 200
    return str(slot_id), str(booking_id)


def put(teacher: TestClient, slot_id: str, **body: str | None):  # type: ignore[no-untyped-def]
    return teacher.put(f"{SLOTS}/{slot_id}/meeting", json=body)


def finish(app: FastAPI, slot_id: str | None = None) -> None:
    past = "starts_at = now() - interval '3 hours', ends_at = now() - interval '2 hours'"
    with app.state.session_factory() as db:
        if slot_id:
            db.execute(
                text("UPDATE teacher_slots SET " + past + " WHERE id = CAST(:id AS uuid)"),  # noqa: S608
                {"id": slot_id},
            )
        else:
            db.execute(text("UPDATE teacher_slots SET " + past))  # noqa: S608
        db.commit()


def test_the_link_reaches_a_confirmed_student_and_the_family_is_told(
    signup: Signup, admin: TestClient
) -> None:
    teacher, _ = approved_teacher(signup, admin)
    student = signup("student")
    slot_id, _ = confirmed_lesson(teacher, student)

    assert student.get(BOOKINGS).json()[0]["meeting_url"].startswith("https://meet.jit.si/EduNova-")
    assert put(teacher, slot_id, meeting_url=MEET).status_code == 200

    assert student.get(BOOKINGS).json()[0]["meeting_url"] == MEET
    assert teacher.get(BOOKINGS).json()[0]["meeting_url"] == MEET
    assert teacher.get(SLOTS).json()[0]["meeting_url"] == MEET
    kinds = [n["type"] for n in student.get("/api/v1/notifications").json()["items"]]
    assert "meeting_link" in kinds


def test_the_link_is_hidden_from_everyone_else(signup: Signup, admin: TestClient) -> None:
    teacher, teacher_id = approved_teacher(signup, admin)
    waiting, outsider = signup("student", "a@example.com"), signup("student", "b@example.com")
    slot_id = teacher.post(SLOTS, json=slot_payload(capacity=3)).json()["id"]
    waiting.post(BOOKINGS, json={"slot_id": slot_id})  # en attente, pas confirmée

    assert waiting.get(BOOKINGS).json()[0]["meeting_url"] is None
    assert outsider.get(BOOKINGS).json() == []
    public = outsider.get(f"/api/v1/teachers/{teacher_id}/slots").json()[0]
    assert public["meeting_url"] is None and public["recording_url"] is None


def test_a_parent_sees_the_link_of_a_childs_confirmed_lesson(
    signup: Signup, admin: TestClient
) -> None:
    from tests.helpers import child_of

    teacher, _ = approved_teacher(signup, admin)
    parent = signup("parent")
    child_of(parent)
    child_id = parent.get("/api/v1/family/children").json()[0]["id"]
    slot_id = teacher.post(SLOTS, json=slot_payload()).json()["id"]
    booking = parent.post(BOOKINGS, json={"slot_id": slot_id, "student_id": child_id}).json()
    teacher.post(f"{BOOKINGS}/{booking['id']}/confirm")

    put(teacher, slot_id, meeting_url=MEET)

    assert parent.get(BOOKINGS).json()[0]["meeting_url"] == MEET


def test_only_https_links_without_credentials_are_accepted(
    signup: Signup, admin: TestClient
) -> None:
    teacher, _ = approved_teacher(signup, admin)
    slot_id = teacher.post(SLOTS, json=slot_payload()).json()["id"]

    for bad in (
        "http://meet.example.org/x",
        "javascript:alert(1)",
        "https://user:pass@meet.example.org/x",
        "meet.example.org/x",
        "https://meet.example.org/" + "a" * 300,
    ):
        assert put(teacher, slot_id, meeting_url=bad).status_code == 422, bad
    assert put(teacher, slot_id, meeting_url=MEET).status_code == 200
    assert put(teacher, slot_id, meeting_url="  ").json()["meeting_url"] is None  # effacé


def test_only_the_owner_sets_links_and_only_for_online_lessons(
    signup: Signup, admin: TestClient
) -> None:
    teacher, _ = approved_teacher(signup, admin)
    other, _ = approved_teacher(signup, admin, "other@example.com")
    online = teacher.post(SLOTS, json=slot_payload()).json()["id"]
    in_person = teacher.post(SLOTS, json={**slot_payload(hours_from_now=72), "mode": "in_person"})

    assert put(other, online, meeting_url=MEET).status_code == 404
    assert signup("student").put(f"{SLOTS}/{online}/meeting", json={}).status_code == 403
    refused = put(teacher, in_person.json()["id"], meeting_url=MEET)
    assert refused.json()["error"]["code"] == "slot_not_online"


def test_the_recording_comes_after_the_lesson_and_replaces_the_link_for_the_student(
    app: FastAPI, signup: Signup, admin: TestClient
) -> None:
    teacher, _ = approved_teacher(signup, admin)
    student = signup("student")
    slot_id, _ = confirmed_lesson(teacher, student)
    put(teacher, slot_id, meeting_url=MEET)

    early = put(teacher, slot_id, meeting_url=MEET, recording_url=RECORDING)
    assert early.json()["error"]["code"] == "recording_too_early"

    finish(app)
    assert put(teacher, slot_id, meeting_url=MEET).json()["error"]["code"] == "lesson_over"
    assert put(teacher, slot_id, recording_url=RECORDING).status_code == 200

    seen = student.get(BOOKINGS).json()[0]
    assert seen["recording_url"] == RECORDING
    assert seen["meeting_url"] is None  # la séance est finie : plus de lien à rejoindre
    kinds = [n["type"] for n in student.get("/api/v1/notifications").json()["items"]]
    assert "recording_ready" in kinds


def test_an_online_slot_gets_its_own_unguessable_room_automatically(
    signup: Signup, admin: TestClient
) -> None:
    teacher, _ = approved_teacher(signup, admin)
    first = teacher.post(SLOTS, json=slot_payload()).json()
    second = teacher.post(SLOTS, json=slot_payload(hours_from_now=72)).json()
    in_person = teacher.post(SLOTS, json={**slot_payload(hours_from_now=96), "mode": "in_person"})

    for slot in (first, second):
        assert re.fullmatch(r"https://meet\.jit\.si/EduNova-[0-9a-f]{20}", slot["meeting_url"])
    assert first["meeting_url"] != second["meeting_url"]
    assert in_person.json()["meeting_url"] is None


def test_the_room_server_is_a_setting(app: FastAPI, signup: Signup, admin: TestClient) -> None:
    app.state.settings = app.state.settings.model_copy(
        update={"meeting_base_url": "https://visio.example.tn/"}
    )
    teacher, _ = approved_teacher(signup, admin)

    slot = teacher.post(SLOTS, json=slot_payload()).json()

    assert slot["meeting_url"].startswith("https://visio.example.tn/EduNova-")


def test_confirming_gives_a_room_to_a_slot_that_has_none(
    app: FastAPI, signup: Signup, admin: TestClient
) -> None:
    teacher, _ = approved_teacher(signup, admin)
    student = signup("student")
    slot_id = teacher.post(SLOTS, json=slot_payload()).json()["id"]
    with app.state.session_factory() as db:
        db.execute(text("UPDATE teacher_slots SET meeting_url = NULL"))
        db.commit()
    booking_id = student.post(BOOKINGS, json={"slot_id": slot_id}).json()["id"]

    teacher.post(f"{BOOKINGS}/{booking_id}/confirm")

    assert student.get(BOOKINGS).json()[0]["meeting_url"].startswith("https://meet.jit.si/")


def test_a_new_room_replaces_the_old_one_and_the_family_is_told(
    signup: Signup, admin: TestClient
) -> None:
    teacher, _ = approved_teacher(signup, admin)
    student = signup("student")
    slot_id, _ = confirmed_lesson(teacher, student)
    old = student.get(BOOKINGS).json()[0]["meeting_url"]

    renewed = teacher.post(f"{SLOTS}/{slot_id}/meeting/generate")

    assert renewed.status_code == 200
    assert renewed.json()["meeting_url"] != old
    assert student.get(BOOKINGS).json()[0]["meeting_url"] == renewed.json()["meeting_url"]
    kinds = [n["type"] for n in student.get("/api/v1/notifications").json()["items"]]
    assert "meeting_link" in kinds


def test_rooms_are_for_the_owner_online_and_unfinished_lessons_only(
    app: FastAPI, signup: Signup, admin: TestClient
) -> None:
    teacher, _ = approved_teacher(signup, admin)
    other, _ = approved_teacher(signup, admin, "other@example.com")
    online = teacher.post(SLOTS, json=slot_payload()).json()["id"]
    in_person = teacher.post(SLOTS, json={**slot_payload(hours_from_now=72), "mode": "in_person"})
    generate = "/meeting/generate"

    assert other.post(f"{SLOTS}/{online}{generate}").status_code == 404
    assert signup("student").post(f"{SLOTS}/{online}{generate}").status_code == 403
    refused = teacher.post(f"{SLOTS}/{in_person.json()['id']}{generate}")
    assert refused.json()["error"]["code"] == "slot_not_online"
    finish(app, online)
    assert teacher.post(f"{SLOTS}/{online}{generate}").json()["error"]["code"] == "lesson_over"
