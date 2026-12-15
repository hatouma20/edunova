"""Chiffres des tableaux de bord de l'enseignant et de l'administration."""

from datetime import UTC, datetime, timedelta

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import text

from tests.conftest import Signup
from tests.helpers import PROFILE, approved_teacher, slot_payload
from tests.test_assessments import Room


def test_each_dashboard_is_reserved_to_its_role(signup: Signup, admin: TestClient) -> None:
    student = signup("student")
    teacher, _ = approved_teacher(signup, admin)

    assert student.get("/api/v1/dashboard/teacher").status_code == 403
    assert student.get("/api/v1/dashboard/admin").status_code == 403
    assert teacher.get("/api/v1/dashboard/admin").status_code == 403
    assert admin.get("/api/v1/dashboard/teacher").status_code == 403


def test_a_new_teacher_sees_zeros_and_the_profile_state(signup: Signup) -> None:
    teacher = signup("teacher")

    data = teacher.get("/api/v1/dashboard/teacher").json()

    assert data["profile_status"] is None
    assert (data["courses_published"], data["courses_draft"], data["students"]) == (0, 0, 0)
    assert data["copies_to_grade"] == 0 and data["rating"] is None
    assert data["next_sessions"] == [] and data["top_courses"] == []


def test_the_teacher_dashboard_counts_courses_students_and_copies_to_grade(
    signup: Signup, admin: TestClient
) -> None:
    room = Room(signup, admin)
    before = room.teacher.get("/api/v1/dashboard/teacher").json()
    room.student.post(f"{room.take}/submit", json={"answers": [0, "Deux moitiés."]})

    after = room.teacher.get("/api/v1/dashboard/teacher").json()

    assert (before["courses_published"], before["students"], before["lessons"]) == (1, 1, 1)
    assert (before["assessments_open"], before["copies_to_grade"]) == (1, 0)
    assert after["copies_to_grade"] == 1
    assert after["grading"] == [
        {
            "assessment_id": room.id,
            "title": "Contrôle des fractions",
            "course_title": after["top_courses"][0]["title"],
            "copies": 1,
        }
    ]
    assert after["top_courses"][0]["students"] == 1
    # Une inscription aujourd'hui : le dernier jour de la série la compte, les 13 autres non.
    assert len(after["enrollments_14d"]) == 14
    assert after["enrollments_14d"][-1] == 1 and sum(after["enrollments_14d"]) == 1
    student_id = room.teacher.get(f"{room.manage}/submissions").json()[0]["student_id"]
    url = f"{room.manage}/submissions/{student_id}/grade"
    assert room.teacher.post(url, json={"points": {"1": 2}}).status_code == 200
    done = room.teacher.get("/api/v1/dashboard/teacher").json()
    assert done["copies_to_grade"] == 0 and done["grading"] == []


def test_a_teacher_only_sees_their_own_figures(signup: Signup, admin: TestClient) -> None:
    Room(signup, admin)
    other, _ = approved_teacher(signup, admin, "other@example.com")

    data = other.get("/api/v1/dashboard/teacher").json()

    assert (data["courses_published"], data["students"], data["lessons"]) == (0, 0, 0)


def test_the_admin_dashboard_counts_the_platform(signup: Signup, admin: TestClient) -> None:
    Room(signup, admin)
    signup("teacher", "waiting@example.com").put("/api/v1/teacher/profile", json=PROFILE)

    data = admin.get("/api/v1/dashboard/admin").json()

    assert data["users"]["student"] == 1 and data["users"]["teacher"] == 2
    assert data["courses_published"] == 1 and data["enrollments"] == 1
    assert data["profiles_pending"] == 1
    assert data["open_reports"] == 0 and data["users_suspended"] == 0
    assert len(data["recent_users"]) == 4
    assert len(data["signups_14d"]) == 14 and data["signups_14d"][-1] == data["users_new_week"]
    assert [(c["lessons"], c["students"]) for c in data["top_courses"]] == [(1, 1)]


def test_the_admin_user_list_can_be_searched(signup: Signup, admin: TestClient) -> None:
    signup("teacher", "sami.benali@example.com", full_name="Sami Ben Ali")
    signup("student", "amal@example.com", full_name="Amal Trabelsi")

    by_name = admin.get("/api/v1/admin/users", params={"q": "ben ali"}).json()
    by_mail = admin.get("/api/v1/admin/users", params={"q": "AMAL@"}).json()
    narrowed = admin.get("/api/v1/admin/users", params={"q": "a", "role": "student"}).json()
    wildcard = admin.get("/api/v1/admin/users", params={"q": "%"}).json()

    assert [user["full_name"] for user in by_name["items"]] == ["Sami Ben Ali"]
    assert [user["full_name"] for user in by_mail["items"]] == ["Amal Trabelsi"]
    assert narrowed["total"] == 1
    assert wildcard["total"] == 0  # « % » est cherché tel quel, ce n'est pas un joker


def test_the_activity_log_names_who_did_what_and_hides_the_address(
    signup: Signup, admin: TestClient
) -> None:
    teacher, teacher_id = approved_teacher(signup, admin)
    student = signup("student", "kid@example.com", full_name="Amal Trabelsi")

    log = admin.get("/api/v1/admin/audit").json()

    assert student.get("/api/v1/dashboard/admin").status_code == 403
    assert teacher.get("/api/v1/admin/audit").status_code == 403
    approved = [item for item in log["items"] if item["action"] == "admin.profile_approved"]
    assert approved[0]["actor_name"] == "Admin"
    assert approved[0]["target_name"] == "Test teacher"
    assert teacher_id
    assert all("ip" not in item for item in log["items"])
    assert log["total"] >= 3
    assert len(admin.get("/api/v1/admin/audit", params={"page_size": 2}).json()["items"]) == 2


def test_the_teacher_dashboard_counts_the_sessions_given_this_month(
    app: FastAPI, signup: Signup, admin: TestClient
) -> None:
    teacher, _ = approved_teacher(signup, admin)
    student = signup("student")
    slot = teacher.post("/api/v1/teacher/slots", json=slot_payload()).json()["id"]
    booking = student.post("/api/v1/bookings", json={"slot_id": slot}).json()["id"]
    pending = teacher.get("/api/v1/dashboard/teacher").json()
    teacher.post(f"/api/v1/bookings/{booking}/confirm")
    upcoming = teacher.get("/api/v1/dashboard/teacher").json()
    start = datetime.now(UTC).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    with app.state.engine.begin() as connection:
        connection.execute(
            text("UPDATE teacher_slots SET starts_at = :s, ends_at = :e"),
            {"s": start, "e": start + timedelta(minutes=1)},
        )

    given = teacher.get("/api/v1/dashboard/teacher").json()

    assert pending["pending_bookings"] == 1 and pending["sessions_month"] == 0
    assert upcoming["pending_bookings"] == 0 and len(upcoming["next_sessions"]) == 1
    assert upcoming["sessions_month"] == 0
    assert (given["sessions_month"], given["income_month_millimes"]) == (1, 30_000)
    assert given["next_sessions"] == []
