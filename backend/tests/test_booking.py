from datetime import UTC, datetime, timedelta

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import text

from tests.conftest import PASSWORD, Signup
from tests.helpers import approved_teacher, child_of, slot_payload

SLOTS = "/api/v1/teacher/slots"
BOOKINGS = "/api/v1/bookings"


def new_slot(teacher: TestClient, **kwargs: int) -> str:
    response = teacher.post(SLOTS, json=slot_payload(**kwargs))
    assert response.status_code == 201, response.text
    return str(response.json()["id"])


def test_an_unapproved_teacher_cannot_publish_slots(signup: Signup) -> None:
    assert signup("teacher").post(SLOTS, json=slot_payload()).status_code == 403


def test_a_teacher_cannot_publish_overlapping_slots(signup: Signup, admin: TestClient) -> None:
    teacher, _ = approved_teacher(signup, admin)
    new_slot(teacher)

    response = teacher.post(SLOTS, json=slot_payload())

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "slot_overlap"


def test_past_slots_are_refused(signup: Signup, admin: TestClient) -> None:
    teacher, _ = approved_teacher(signup, admin)

    assert teacher.post(SLOTS, json=slot_payload(hours_from_now=-2)).status_code == 422


def test_an_individual_slot_is_booked_only_once(signup: Signup, admin: TestClient) -> None:
    teacher, teacher_id = approved_teacher(signup, admin)
    slot_id = new_slot(teacher)
    first, second = signup("student", "a@example.com"), signup("student", "b@example.com")

    assert first.post(BOOKINGS, json={"slot_id": slot_id}).status_code == 201
    refused = second.post(BOOKINGS, json={"slot_id": slot_id})

    assert refused.json()["error"]["code"] == "slot_full"
    assert second.get(f"/api/v1/teachers/{teacher_id}/slots").json()[0]["remaining"] == 0


def test_a_group_slot_counts_its_places(signup: Signup, admin: TestClient) -> None:
    teacher, _ = approved_teacher(signup, admin)
    slot_id = new_slot(teacher, capacity=2)
    students = [signup("student", f"{name}@example.com") for name in "abc"]

    codes = [s.post(BOOKINGS, json={"slot_id": slot_id}).status_code for s in students]

    assert codes == [201, 201, 409]
    assert students[0].post(BOOKINGS, json={"slot_id": slot_id}).status_code == 409


def test_a_student_cannot_be_in_two_lessons_at_once(signup: Signup, admin: TestClient) -> None:
    first, _ = approved_teacher(signup, admin)
    second, _ = approved_teacher(signup, admin, "other@example.com")
    student = signup("student")
    student.post(BOOKINGS, json={"slot_id": new_slot(first)})

    response = student.post(BOOKINGS, json={"slot_id": new_slot(second)})

    assert response.json()["error"]["code"] == "student_busy"


def test_a_parent_books_for_a_child_and_the_child_cannot(
    app: FastAPI, signup: Signup, admin: TestClient
) -> None:
    teacher, _ = approved_teacher(signup, admin)
    slot_id = new_slot(teacher)
    parent = signup("parent")
    child_id = child_of(parent)
    child = TestClient(app)
    login = child.post("/api/v1/auth/login", json={"identifier": "yassine", "password": PASSWORD})
    child.headers["X-CSRF-Token"] = login.json()["csrf_token"]

    assert child.post(BOOKINGS, json={"slot_id": slot_id}).status_code == 403
    booked = parent.post(BOOKINGS, json={"slot_id": slot_id, "student_id": child_id})
    assert booked.status_code == 201
    assert booked.json()["price_millimes"] == 30_000
    assert [b["student_name"] for b in child.get(BOOKINGS).json()] == ["yassine"]


def test_a_parent_cannot_book_for_someone_elses_child(signup: Signup, admin: TestClient) -> None:
    teacher, _ = approved_teacher(signup, admin)
    child_id = child_of(signup("parent"))
    stranger = signup("parent", "other@example.com")

    response = stranger.post(BOOKINGS, json={"slot_id": new_slot(teacher), "student_id": child_id})

    assert response.status_code == 404


def test_confirmation_and_cancellation_notify_the_other_side(
    signup: Signup, admin: TestClient
) -> None:
    teacher, _ = approved_teacher(signup, admin)
    slot_id = new_slot(teacher)
    student = signup("student")
    booking_id = student.post(BOOKINGS, json={"slot_id": slot_id}).json()["id"]
    stranger = signup("student", "other@example.com")

    assert stranger.post(f"{BOOKINGS}/{booking_id}/cancel").status_code == 404
    assert student.post(f"{BOOKINGS}/{booking_id}/confirm").status_code == 403
    assert teacher.post(f"{BOOKINGS}/{booking_id}/confirm").json()["status"] == "confirmed"
    assert student.post(f"{BOOKINGS}/{booking_id}/cancel").json()["status"] == "cancelled"
    mine = student.get("/api/v1/notifications").json()
    theirs = teacher.get("/api/v1/notifications").json()
    assert [n["type"] for n in mine["items"]] == ["booking_confirmed"]
    assert [n["type"] for n in theirs["items"]][:2] == ["booking_cancelled", "booking_requested"]
    student.post("/api/v1/notifications/read")
    assert student.get("/api/v1/notifications").json()["unread"] == 0


def test_rescheduling_frees_the_previous_slot(signup: Signup, admin: TestClient) -> None:
    teacher, teacher_id = approved_teacher(signup, admin)
    old, new = new_slot(teacher), new_slot(teacher, hours_from_now=72)
    student = signup("student")
    booking_id = student.post(BOOKINGS, json={"slot_id": old}).json()["id"]

    moved = student.post(f"{BOOKINGS}/{booking_id}/reschedule", json={"slot_id": new})

    assert moved.status_code == 201
    free = student.get(f"/api/v1/teachers/{teacher_id}/slots").json()
    assert {s["id"]: s["remaining"] for s in free} == {old: 1, new: 0}


def test_reviews_require_a_finished_confirmed_lesson(
    app: FastAPI, client: TestClient, signup: Signup, admin: TestClient
) -> None:
    teacher, teacher_id = approved_teacher(signup, admin)
    student = signup("student")
    booking_id = student.post(BOOKINGS, json={"slot_id": new_slot(teacher)}).json()["id"]
    teacher.post(f"{BOOKINGS}/{booking_id}/confirm")
    review = {"rating": 5, "comment": "Très clair"}

    assert student.post(f"{BOOKINGS}/{booking_id}/review", json=review).status_code == 409
    with app.state.engine.begin() as connection:
        past = datetime.now(UTC) - timedelta(days=2)
        connection.execute(
            text("UPDATE teacher_slots SET starts_at = :s, ends_at = :e"),
            {"s": past, "e": past + timedelta(hours=1)},
        )
    assert student.post(f"{BOOKINGS}/{booking_id}/review", json=review).status_code == 201
    assert student.post(f"{BOOKINGS}/{booking_id}/review", json=review).status_code == 409
    profile = client.get(f"/api/v1/teachers/{teacher_id}").json()
    assert (profile["rating"], profile["review_count"]) == (5.0, 1)
