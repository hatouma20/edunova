"""Créneaux fiables : un créneau en cours reste visible et annulable ; un conflit est clair."""

from datetime import UTC, datetime, timedelta

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import text

from tests.conftest import Signup
from tests.helpers import approved_teacher, slot_payload

SLOTS = "/api/v1/teacher/slots"
BOOKINGS = "/api/v1/bookings"


def shift(app: FastAPI, slot_id: str, start_min: int, end_min: int) -> None:
    with app.state.session_factory() as db:
        db.execute(
            text(
                "UPDATE teacher_slots SET starts_at = now() + make_interval(mins => :a), "
                "ends_at = now() + make_interval(mins => :b) WHERE id = CAST(:id AS uuid)"
            ),
            {"id": slot_id, "a": start_min, "b": end_min},
        )
        db.commit()


def test_moving_a_slot_onto_another_is_a_clear_conflict(signup: Signup, admin: TestClient) -> None:
    teacher, _ = approved_teacher(signup, admin)
    first = teacher.post(SLOTS, json=slot_payload(48)).json()
    second = teacher.post(SLOTS, json=slot_payload(72)).json()

    clash = {"starts_at": first["starts_at"], "ends_at": first["ends_at"], "capacity": 1}
    refused = teacher.patch(f"{SLOTS}/{second['id']}", json=clash)

    assert refused.status_code == 409
    assert refused.json()["error"]["code"] == "slot_overlap"
    kept = {s["id"]: s for s in teacher.get(SLOTS).json()}
    assert kept[second["id"]]["starts_at"] == second["starts_at"]


def test_a_slot_in_progress_stays_in_the_teachers_list_and_can_be_cancelled(
    signup: Signup, admin: TestClient, app: FastAPI
) -> None:
    teacher, teacher_id = approved_teacher(signup, admin)
    student = signup("student")
    slot = teacher.post(SLOTS, json=slot_payload(48)).json()
    booking = student.post(BOOKINGS, json={"slot_id": slot["id"]}).json()
    assert teacher.post(f"{BOOKINGS}/{booking['id']}/confirm").status_code == 200
    shift(app, slot["id"], -10, 50)

    mine = teacher.get(SLOTS).json()
    assert [s["id"] for s in mine] == [slot["id"]] and mine[0]["meeting_url"]
    assert student.get(f"/api/v1/teachers/{teacher_id}/slots").json() == []  # plus réservable
    blocked = teacher.post(SLOTS, json=_in(20))
    assert blocked.status_code == 409  # l'horaire est bien pris tant que la séance est là

    assert teacher.delete(f"{SLOTS}/{slot['id']}").status_code == 204
    assert teacher.get(SLOTS).json() == []
    assert student.get(BOOKINGS).json()[0]["status"] == "cancelled"
    kinds = [n["type"] for n in student.get("/api/v1/notifications").json()["items"]]
    assert "booking_cancelled" in kinds
    assert teacher.post(SLOTS, json=_in(20)).status_code == 201  # l'horaire est libre


def test_a_finished_slot_can_no_longer_be_cancelled(
    signup: Signup, admin: TestClient, app: FastAPI
) -> None:
    teacher, _ = approved_teacher(signup, admin)
    slot = teacher.post(SLOTS, json=slot_payload(48)).json()
    shift(app, slot["id"], -180, -120)

    assert teacher.delete(f"{SLOTS}/{slot['id']}").status_code == 404
    assert teacher.get(SLOTS).json() == []


def _in(minutes: int) -> dict[str, object]:
    start = datetime.now(UTC).replace(microsecond=0) + timedelta(minutes=minutes)
    return {
        "starts_at": start.isoformat(),
        "ends_at": (start + timedelta(hours=1)).isoformat(),
        "capacity": 1,
        "mode": "online",
    }
