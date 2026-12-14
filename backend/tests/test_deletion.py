"""Suppression de compte : définitive, et sans surprendre les autres."""

from datetime import date

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import or_, select

from app.core.db import Base
from app.modules.users.models import AuditLog, User
from tests.conftest import PASSWORD, Signup
from tests.helpers import approved_teacher, child_of, slot_payload
from tests.test_courses import published_course

DELETE = "/api/v1/auth/delete-account"
LOGIN = "/api/v1/auth/login"


def me(client: TestClient) -> str:
    return str(client.get("/api/v1/auth/me").json()["user"]["id"])


def types(client: TestClient) -> list[str]:
    return [item["type"] for item in client.get("/api/v1/notifications").json()["items"]]


def traces(app: FastAPI, user_id: str) -> list[str]:
    """Les tables qui désignent encore cette personne, y compris celles ajoutées plus tard."""
    found = []
    with app.state.session_factory() as db:
        for table in Base.metadata.sorted_tables:
            links = [key.parent for key in table.foreign_keys if key.column.table.name == "users"]
            if table.name == "users":
                links = [table.c.id]
            if (
                links
                and db.execute(select(table).where(or_(*[c == user_id for c in links]))).first()
            ):
                found.append(table.name)
    return found


def family_with_history(signup: Signup, admin: TestClient) -> tuple[TestClient, TestClient, str]:
    """Un enseignant, un parent, et un enfant qui a suivi un cours et réservé une séance."""
    teacher, _ = approved_teacher(signup, admin)
    course_id, lesson_id = published_course(teacher)
    parent = signup("parent")
    child_id = child_of(parent)
    enrol = {"student_id": child_id}
    parent.post(f"/api/v1/courses/{course_id}/enroll", json=enrol)
    slot = teacher.post("/api/v1/teacher/slots", json=slot_payload()).json()["id"]
    booking = parent.post("/api/v1/bookings", json={"slot_id": slot, "student_id": child_id})
    assert booking.status_code == 201, booking.text
    parent.post(f"/api/v1/lessons/{lesson_id}/report", json={"reason": "Contenu inadapté."})
    return teacher, parent, child_id


def test_a_parent_erases_the_whole_family_without_leaving_traces(
    app: FastAPI, signup: Signup, admin: TestClient
) -> None:
    teacher, parent, child_id = family_with_history(signup, admin)
    parent_id = me(parent)
    assert "yassine" in teacher.get("/api/v1/notifications").text

    wrong = parent.post(DELETE, json={"password": "pas-le-bon-mot"})
    assert (wrong.status_code, wrong.json()["error"]["code"]) == (403, "invalid_credentials")
    assert traces(app, parent_id)

    assert parent.post(DELETE, json={"password": PASSWORD}).status_code == 204

    assert traces(app, parent_id) == [] and traces(app, child_id) == []
    assert parent.get("/api/v1/auth/me").status_code == 401
    credentials = {"identifier": "yassine", "password": PASSWORD}
    assert TestClient(app).post(LOGIN, json=credentials).status_code == 401
    # L'enseignant apprend que la séance est annulée, et ne garde pas le nom de l'enfant.
    assert "booking_cancelled" in types(teacher)
    assert "yassine" not in teacher.get("/api/v1/notifications").text
    with app.state.session_factory() as db:
        kept = db.scalars(select(AuditLog.ip).where(AuditLog.actor_id.is_(None))).all()
    assert all(ip is None for ip in kept)


def test_who_may_delete_their_own_account(app: FastAPI, signup: Signup, admin: TestClient) -> None:
    teacher = signup("teacher")
    parent = signup("parent")
    grown_up = child_of(parent, "grand")
    child_of(parent, "petit")
    child = TestClient(app)
    signed_in = child.post(LOGIN, json={"identifier": "petit", "password": PASSWORD}).json()
    child.headers["X-CSRF-Token"] = signed_in["csrf_token"]
    confirm = {"password": PASSWORD}

    assert teacher.post(DELETE, json=confirm).json()["error"]["code"] == "ask_administrator"
    assert child.post(DELETE, json=confirm).json()["error"]["code"] == "ask_parent"
    assert admin.post(DELETE, json=confirm).status_code == 403
    assert signup("student").post(DELETE, json=confirm).status_code == 204

    # Devenu majeur, l'ancien enfant décide lui-même de son compte.
    with app.state.session_factory() as db:
        db.get_one(User, grown_up).birth_date = date(2000, 1, 1)
        db.commit()
    assert parent.post(DELETE, json=confirm).status_code == 204
    assert (
        TestClient(app).post(LOGIN, json={"identifier": "grand", "password": PASSWORD}).status_code
        == 200
    )
    assert (
        TestClient(app).post(LOGIN, json={"identifier": "petit", "password": PASSWORD}).status_code
        == 401
    )


def test_an_administrator_deletes_a_teacher_knowing_what_disappears(
    app: FastAPI, signup: Signup, admin: TestClient
) -> None:
    teacher, parent, child_id = family_with_history(signup, admin)
    teacher_id = me(teacher)
    url = f"/api/v1/admin/users/{teacher_id}"

    assert parent.delete(url).status_code == 403
    assert admin.delete(f"/api/v1/admin/users/{me(parent)}").status_code == 403
    impact = admin.get(f"{url}/deletion").json()
    assert impact == {"courses": 1, "students": 1, "bookings": 1}

    assert admin.delete(url).status_code == 204

    assert traces(app, teacher_id) == []
    assert parent.get("/api/v1/courses").json() == []
    assert {"course_removed", "booking_cancelled"} <= set(types(parent))
    assert traces(app, child_id)  # l'élève, lui, reste
