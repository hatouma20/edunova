"""Demande de séance : le parent écrit à un enseignant, qui accepte ou refuse."""

from typing import Any

from fastapi.testclient import TestClient

from tests.conftest import Signup
from tests.helpers import PROFILE, approved_teacher, child_of

URL = "/api/v1/session-requests"


def ask(parent: TestClient, teacher_id: str, child_id: str | None, **extra: Any) -> Any:
    body = {"teacher_id": teacher_id, "student_id": child_id, "subject": "math", **extra}
    return parent.post(URL, json=body)


def test_a_parent_asks_a_teacher_for_a_session_and_the_teacher_is_told(
    signup: Signup, admin: TestClient
) -> None:
    teacher, teacher_id = approved_teacher(signup, admin)
    parent = signup("parent", "mum@example.com")
    child = child_of(parent)

    response = ask(parent, teacher_id, child, message="  Yassine prépare le brevet.  ")

    assert response.status_code == 201
    body = response.json()
    assert (body["status"], body["subject"], body["message"]) == (
        "pending",
        "math",
        "Yassine prépare le brevet.",
    )
    assert body["student_name"] == "yassine"
    assert [item["id"] for item in teacher.get(URL).json()] == [body["id"]]
    note = teacher.get("/api/v1/notifications").json()["items"][0]
    assert (note["type"], note["params"]) == (
        "session_requested",
        {"student": "yassine", "subject": "math"},
    )


def test_the_teacher_accepts_or_declines_and_the_family_is_told(
    signup: Signup, admin: TestClient
) -> None:
    teacher, teacher_id = approved_teacher(signup, admin)
    parent = signup("parent", "mum@example.com")
    first, second = child_of(parent, "yassine"), child_of(parent, "salma")
    one = ask(parent, teacher_id, first).json()["id"]
    two = ask(parent, teacher_id, second).json()["id"]

    accepted = teacher.post(f"{URL}/{one}/accept")
    declined = teacher.post(f"{URL}/{two}/decline")

    assert (accepted.json()["status"], declined.json()["status"]) == ("accepted", "declined")
    kinds = [n["type"] for n in parent.get("/api/v1/notifications").json()["items"]]
    assert sorted(kinds) == ["request_accepted", "request_declined"]
    again = teacher.post(f"{URL}/{one}/decline")
    assert (again.status_code, again.json()["error"]["code"]) == (409, "request_closed")


def test_one_waiting_request_per_child_and_teacher(signup: Signup, admin: TestClient) -> None:
    teacher, teacher_id = approved_teacher(signup, admin)
    parent = signup("parent", "mum@example.com")
    child = child_of(parent)
    first = ask(parent, teacher_id, child).json()["id"]

    second = ask(parent, teacher_id, child)

    assert (second.status_code, second.json()["error"]["code"]) == (409, "already_requested")
    teacher.post(f"{URL}/{first}/decline")
    assert ask(parent, teacher_id, child).status_code == 201  # une fois la réponse donnée


def test_the_parent_can_withdraw_a_waiting_request(signup: Signup, admin: TestClient) -> None:
    teacher, teacher_id = approved_teacher(signup, admin)
    parent = signup("parent", "mum@example.com")
    request_id = ask(parent, teacher_id, child_of(parent)).json()["id"]

    cancelled = parent.post(f"{URL}/{request_id}/cancel")

    assert cancelled.json()["status"] == "cancelled"
    assert teacher.post(f"{URL}/{request_id}/accept").json()["error"]["code"] == "request_closed"
    assert teacher.post(f"{URL}/{request_id}/cancel").status_code == 403


def test_only_an_approved_teacher_teaching_that_subject_can_be_asked(
    signup: Signup, admin: TestClient
) -> None:
    _, teacher_id = approved_teacher(signup, admin)
    newcomer = signup("teacher", "new@example.com")
    parent = signup("parent", "mum@example.com")
    child = child_of(parent)

    assert (
        ask(parent, teacher_id, child, subject="physics").json()["error"]["code"]
        == "invalid_subject"
    )
    newcomer_id = newcomer.put("/api/v1/teacher/profile", json=PROFILE).json()["id"]
    assert ask(parent, newcomer_id, child).status_code == 404  # profil pas encore validé
    assert ask(parent, "00000000-0000-0000-0000-000000000000", child).status_code == 404
    assert (
        parent.post(
            URL,
            json={
                "teacher_id": teacher_id,
                "student_id": child,
                "subject": "math",
                "message": "x" * 501,
            },
        ).status_code
        == 422
    )


def test_a_parent_only_speaks_for_their_own_children(signup: Signup, admin: TestClient) -> None:
    teacher, teacher_id = approved_teacher(signup, admin)
    parent = signup("parent", "mum@example.com")
    other = signup("parent", "other@example.com")
    child = child_of(parent)
    other_child = child_of(other, "karim")
    request_id = ask(parent, teacher_id, child).json()["id"]

    assert ask(other, teacher_id, child).status_code == 404
    assert ask(parent, teacher_id, None).status_code == 403  # un parent doit nommer l'enfant
    assert other.get(URL).json() == []
    assert other.post(f"{URL}/{request_id}/cancel").status_code == 404
    assert ask(other, teacher_id, other_child).status_code == 201


def test_an_adult_student_asks_for_themselves_and_a_teacher_only_sees_their_own(
    signup: Signup, admin: TestClient
) -> None:
    teacher, teacher_id = approved_teacher(signup, admin)
    rival, _ = approved_teacher(signup, admin, "rival@example.com")
    parent = signup("parent", "mum@example.com")
    request_id = ask(parent, teacher_id, child_of(parent)).json()["id"]

    adult = signup("student", "adult@example.com")
    own = adult.post(URL, json={"teacher_id": teacher_id, "subject": "math"})
    assert own.status_code == 201
    assert adult.get(URL).json()[0]["id"] == own.json()["id"]
    assert rival.get(URL).json() == []
    assert rival.post(f"{URL}/{request_id}/accept").status_code == 404
    assert parent.post(f"{URL}/{request_id}/accept").status_code == 403
