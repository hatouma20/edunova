"""Les élèves d'un enseignant : inscrits, élèves ayant réservé, demandes acceptées."""

from fastapi.testclient import TestClient

from tests.conftest import Signup
from tests.helpers import approved_teacher, child_of, slot_payload

STUDENTS = "/api/v1/teacher/students"
REQUESTS = "/api/v1/session-requests"


def ask(parent: TestClient, teacher_id: str, child: str) -> str:
    body = {"teacher_id": teacher_id, "student_id": child, "subject": "math"}
    return str(parent.post(REQUESTS, json=body).json()["id"])


def test_a_student_whose_request_was_accepted_joins_the_teachers_students(
    signup: Signup, admin: TestClient
) -> None:
    teacher, teacher_id = approved_teacher(signup, admin)
    parent = signup("parent", "mum@example.com")
    waiting, accepted, declined = (child_of(parent, name) for name in ("amal", "yassine", "salma"))
    ask(parent, teacher_id, waiting)
    teacher.post(f"{REQUESTS}/{ask(parent, teacher_id, accepted)}/accept")
    teacher.post(f"{REQUESTS}/{ask(parent, teacher_id, declined)}/decline")

    listed = teacher.get(STUDENTS).json()
    dashboard = teacher.get("/api/v1/dashboard/teacher").json()

    assert [(line["id"], line["accepted_request"]) for line in listed] == [(accepted, True)]
    assert dashboard["students"] == 1
    assert [pupil["name"] for pupil in dashboard["pupils"]] == ["yassine"]


def test_a_student_with_a_booking_is_listed_once_even_with_an_accepted_request(
    signup: Signup, admin: TestClient
) -> None:
    teacher, teacher_id = approved_teacher(signup, admin)
    parent = signup("parent", "mum@example.com")
    child, other = child_of(parent, "yassine"), child_of(parent, "salma")
    teacher.post(f"{REQUESTS}/{ask(parent, teacher_id, child)}/accept")
    for student, hours in ((child, 48), (other, 72)):
        slot = teacher.post("/api/v1/teacher/slots", json=slot_payload(hours_from_now=hours))
        parent.post("/api/v1/bookings", json={"slot_id": slot.json()["id"], "student_id": student})
    cancelled = parent.get("/api/v1/bookings").json()
    to_cancel = next(item for item in cancelled if item["student_id"] == other)
    parent.post(f"/api/v1/bookings/{to_cancel['id']}/cancel")

    listed = {line["full_name"]: line for line in teacher.get(STUDENTS).json()}

    assert list(listed) == ["yassine"]  # la réservation annulée de salma ne la rend pas élève
    assert (listed["yassine"]["sessions"], listed["yassine"]["accepted_request"]) == (1, True)


def test_the_list_is_private_to_the_teacher(signup: Signup, admin: TestClient) -> None:
    teacher, teacher_id = approved_teacher(signup, admin)
    rival, _ = approved_teacher(signup, admin, "rival@example.com")
    parent = signup("parent", "mum@example.com")
    teacher.post(f"{REQUESTS}/{ask(parent, teacher_id, child_of(parent))}/accept")

    assert rival.get(STUDENTS).json() == []
    assert parent.get(STUDENTS).status_code == 403
    assert signup("student", "adult@example.com").get(STUDENTS).status_code == 403
