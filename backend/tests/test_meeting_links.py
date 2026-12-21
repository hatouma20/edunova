"""Salle de visio d'une séance en ligne : créée par le serveur, enregistrée sans rien coller."""

import re
from datetime import datetime, timedelta
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import text

from tests.conftest import Signup
from tests.helpers import approved_teacher, slot_payload

SLOTS = "/api/v1/teacher/slots"
BOOKINGS = "/api/v1/bookings"
MEET = "https://meet.example.org/abc-defg-hij"
TOKEN = "jeton-de-test-assez-long"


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


def record(app: FastAPI, teacher: TestClient, url: str, data: bytes = b"\x00 ftypmp42") -> int:
    """La vidéo que l'enregistreur (Jibri) envoie en fin de séance."""
    return teacher.post(
        f"/api/v1/internal/recordings/{url.rsplit('/', 1)[-1].lower()}",
        content=data,
        headers={"X-Recording-Token": TOKEN},
    ).status_code


def test_the_recording_arrives_by_itself_and_the_student_watches_it(
    app: FastAPI, signup: Signup, admin: TestClient, tmp_path: Path
) -> None:
    app.state.settings.recordings_dir = str(tmp_path)
    app.state.settings.recording_token = TOKEN
    teacher, _ = approved_teacher(signup, admin)
    student, outsider = signup("student"), signup("student", "other@example.com")
    slot_id, booking_id = confirmed_lesson(teacher, student)
    room = teacher.get(SLOTS).json()[0]["meeting_url"]

    assert student.get(BOOKINGS).json()[0]["recording_url"] is None
    assert record(app, teacher, room) == 204
    finish(app)

    seen = student.get(BOOKINGS).json()[0]
    assert seen["recording_url"] == f"{BOOKINGS}/{booking_id}/recording"
    assert seen["meeting_url"] is None  # la séance est finie : plus de lien à rejoindre
    video = student.get(seen["recording_url"])
    assert video.status_code == 200 and video.content.endswith(b"mp42")
    assert teacher.get(f"{SLOTS}/{slot_id}/recording").status_code == 200
    assert outsider.get(seen["recording_url"]).status_code == 404
    kinds = [n["type"] for n in student.get("/api/v1/notifications").json()["items"]]
    assert "recording_ready" in kinds


def test_the_teacher_deletes_a_recording_and_the_file_goes(
    app: FastAPI, signup: Signup, admin: TestClient, tmp_path: Path
) -> None:
    app.state.settings.recordings_dir = str(tmp_path)
    app.state.settings.recording_token = TOKEN
    teacher, _ = approved_teacher(signup, admin)
    student = signup("student")
    slot_id, _ = confirmed_lesson(teacher, student)
    record(app, teacher, teacher.get(SLOTS).json()[0]["meeting_url"])
    assert len(list(tmp_path.iterdir())) == 1

    assert student.delete(f"{SLOTS}/{slot_id}/recording").status_code == 403
    assert teacher.delete(f"{SLOTS}/{slot_id}/recording").status_code == 204
    assert list(tmp_path.iterdir()) == []
    assert teacher.get(SLOTS).json()[0]["recording_url"] is None
    assert teacher.delete(f"{SLOTS}/{slot_id}/recording").status_code == 404


def test_the_slot_can_be_moved_and_its_students_are_told(signup: Signup, admin: TestClient) -> None:
    teacher, _ = approved_teacher(signup, admin)
    student = signup("student")
    slot_id, _ = confirmed_lesson(teacher, student)
    later = slot_payload(hours_from_now=96, capacity=2)

    changed = teacher.patch(
        f"{SLOTS}/{slot_id}", json={k: later[k] for k in ("starts_at", "ends_at", "capacity")}
    )
    assert changed.status_code == 200, changed.text
    assert changed.json()["capacity"] == 2
    assert changed.json()["starts_at"].startswith(str(later["starts_at"])[:13])
    kinds = [n["type"] for n in student.get("/api/v1/notifications").json()["items"]]
    assert "slot_changed" in kinds


def test_a_slot_cannot_be_edited_below_its_bookings_into_the_past_or_by_a_stranger(
    signup: Signup, admin: TestClient
) -> None:
    teacher, _ = approved_teacher(signup, admin)
    other, _ = approved_teacher(signup, admin, "other@example.com")
    first, second = signup("student", "a@example.com"), signup("student", "b@example.com")
    slot_id = teacher.post(SLOTS, json=slot_payload(capacity=2)).json()["id"]
    for who in (first, second):
        who.post(BOOKINGS, json={"slot_id": slot_id})
    same = slot_payload(capacity=2)

    def edit(client: TestClient, **changes: object):  # type: ignore[no-untyped-def]
        keys = ("starts_at", "ends_at", "capacity")
        return client.patch(f"{SLOTS}/{slot_id}", json={**{k: same[k] for k in keys}, **changes})

    assert edit(teacher, capacity=1).json()["error"]["code"] == "capacity_below_bookings"
    assert edit(other).status_code == 404
    past = slot_payload(hours_from_now=-5)
    assert edit(teacher, starts_at=past["starts_at"], ends_at=past["ends_at"]).status_code == 422


def test_pasting_another_tools_link_does_not_take_a_recording_link_any_more(
    signup: Signup, admin: TestClient
) -> None:
    teacher, _ = approved_teacher(signup, admin)
    slot_id, _ = confirmed_lesson(teacher, signup("student"))
    seen = put(teacher, slot_id, meeting_url=MEET, recording_url="https://x.example.org/r")
    assert seen.status_code == 200 and seen.json()["recording_url"] is None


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


def test_a_slot_can_be_repeated_every_week_with_a_room_of_its_own(
    signup: Signup, admin: TestClient
) -> None:
    teacher, _ = approved_teacher(signup, admin)
    first = slot_payload(hours_from_now=48)

    made = teacher.post(f"{SLOTS}/series", json={**first, "weeks": 4})

    assert made.status_code == 201, made.text
    created = made.json()["created"]
    assert len(created) == 4 and made.json()["skipped"] == []
    starts = [datetime.fromisoformat(slot["starts_at"]) for slot in created]
    assert [b - a for a, b in zip(starts, starts[1:], strict=False)] == [timedelta(weeks=1)] * 3
    assert len({slot["meeting_url"] for slot in created}) == 4  # une salle par séance
    assert len(teacher.get(SLOTS).json()) == 4


def test_a_busy_week_is_skipped_and_the_others_are_kept(signup: Signup, admin: TestClient) -> None:
    teacher, _ = approved_teacher(signup, admin)
    first = slot_payload(hours_from_now=48)
    teacher.post(
        SLOTS, json={**first, "starts_at": _shift(first, 1)[0], "ends_at": _shift(first, 1)[1]}
    )

    made = teacher.post(f"{SLOTS}/series", json={**first, "weeks": 3})

    assert made.status_code == 201
    assert len(made.json()["created"]) == 2 and len(made.json()["skipped"]) == 1
    assert len(teacher.get(SLOTS).json()) == 3


def test_a_series_that_fits_nowhere_is_refused_and_its_limits_are_checked(
    signup: Signup, admin: TestClient
) -> None:
    teacher, _ = approved_teacher(signup, admin)
    first = slot_payload(hours_from_now=48)
    teacher.post(f"{SLOTS}/series", json={**first, "weeks": 2})

    again = teacher.post(f"{SLOTS}/series", json={**first, "weeks": 2})
    assert again.json()["error"]["code"] == "slot_overlap"
    assert teacher.post(f"{SLOTS}/series", json={**first, "weeks": 1}).status_code == 422
    assert teacher.post(f"{SLOTS}/series", json={**first, "weeks": 27}).status_code == 422
    past = slot_payload(hours_from_now=-5)
    assert teacher.post(f"{SLOTS}/series", json={**past, "weeks": 3}).status_code == 422
    assert signup("student").post(f"{SLOTS}/series", json={**first, "weeks": 3}).status_code == 403


def _shift(slot: dict[str, object], weeks: int) -> tuple[str, str]:
    start = datetime.fromisoformat(str(slot["starts_at"])) + timedelta(weeks=weeks)
    end = datetime.fromisoformat(str(slot["ends_at"])) + timedelta(weeks=weeks)
    return start.isoformat(), end.isoformat()
