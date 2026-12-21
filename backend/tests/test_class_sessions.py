"""Séances de classe : lien envoyé aux élèves inscrits, enregistrement reçu puis visible."""

from datetime import UTC, datetime, timedelta
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import text

from tests.conftest import Signup
from tests.helpers import approved_teacher
from tests.test_courses import published_course

TOKEN = "jeton-de-test-assez-long"


def body(hours: float = 48, **changes: object) -> dict[str, object]:
    start = datetime.now(UTC).replace(microsecond=0) + timedelta(hours=hours)
    return {
        "title": "Révision des fractions",
        "starts_at": start.isoformat(),
        "duration_minutes": 60,
        **changes,
    }


class Class:
    def __init__(self, signup: Signup, admin: TestClient, app: FastAPI, tmp_path: Path) -> None:
        app.state.settings.recordings_dir = str(tmp_path)
        app.state.settings.recording_token = TOKEN
        self.app = app
        self.teacher, _ = approved_teacher(signup, admin)
        self.course_id, _ = published_course(self.teacher)
        self.student = signup("student")
        self.student.post(f"/api/v1/courses/{self.course_id}/enroll", json={})
        self.url = f"/api/v1/teacher/courses/{self.course_id}/sessions"

    def create(self, **changes: object) -> dict[str, str]:
        created = self.teacher.post(self.url, json=body(**changes))  # type: ignore[arg-type]
        assert created.status_code == 201, created.text
        return created.json()  # type: ignore[no-any-return]

    def room(self, session: dict[str, str]) -> str:
        return session["meeting_url"].rsplit("/", 1)[-1].lower()

    def record(self, session: dict[str, str], data: bytes = b"video") -> int:
        return self.teacher.post(
            f"/api/v1/internal/recordings/{self.room(session)}",
            content=data,
            headers={"X-Recording-Token": TOKEN},
        ).status_code

    def move(self, minutes_from_now: int) -> None:
        with self.app.state.session_factory() as db:
            db.execute(
                text(
                    "UPDATE class_sessions SET starts_at = now() + make_interval(mins => :m), "
                    "ends_at = now() + make_interval(mins => :m + 60)"
                ),
                {"m": minutes_from_now},
            )
            db.commit()


def test_the_enrolled_student_is_told_and_gets_the_link_when_it_opens(
    signup: Signup, admin: TestClient, app: FastAPI, tmp_path: Path
) -> None:
    room = Class(signup, admin, app, tmp_path)
    session = room.create()
    outsider = signup("student", "other@example.com")

    notes = room.student.get("/api/v1/notifications").json()["items"]
    follow = f"/api/v1/courses/{room.course_id}/sessions"
    early = room.student.get(follow).json()[0]
    room.move(10)
    open_now = room.student.get(follow).json()[0]

    assert any(note["type"] == "class_session_new" for note in notes)
    assert session["meeting_url"].startswith("https://meet.jit.si/EduNova-")
    assert early["meeting_url"] is None
    assert open_now["meeting_url"] == session["meeting_url"]
    assert outsider.get(follow).status_code == 404


def test_a_session_cannot_start_in_the_past_nor_belong_to_another_teacher(
    signup: Signup, admin: TestClient, app: FastAPI, tmp_path: Path
) -> None:
    room = Class(signup, admin, app, tmp_path)
    intruder, _ = approved_teacher(signup, admin, "intruder@example.com")

    past = room.teacher.post(room.url, json=body(hours=-3))
    foreign = intruder.post(room.url, json=body())

    assert past.json()["error"]["code"] == "session_in_the_past"
    assert foreign.status_code == 404


def test_the_recorder_needs_the_token_and_the_student_then_watches(
    signup: Signup, admin: TestClient, app: FastAPI, tmp_path: Path
) -> None:
    room = Class(signup, admin, app, tmp_path)
    session = room.create()
    refused = room.teacher.post(
        f"/api/v1/internal/recordings/{room.room(session)}",
        content=b"x",
        headers={"X-Recording-Token": "faux"},
    )
    unknown = room.teacher.post(
        "/api/v1/internal/recordings/salle-inconnue",
        content=b"x",
        headers={"X-Recording-Token": TOKEN},
    )

    assert refused.status_code == 403
    assert unknown.status_code == 404
    assert room.record(session, b"\x00\x00\x00 ftypmp42") == 204
    listed = room.student.get(f"/api/v1/courses/{room.course_id}/sessions").json()[0]
    video = room.student.get(f"/api/v1/sessions/{session['id']}/recording")
    notes = room.student.get("/api/v1/notifications").json()["items"]

    assert listed["has_recording"] is True
    assert video.status_code == 200 and video.content.endswith(b"mp42")
    assert any(note["type"] == "class_recording_ready" for note in notes)
    assert (
        signup("student", "other@example.com")
        .get(f"/api/v1/sessions/{session['id']}/recording")
        .status_code
        == 404
    )


def test_reception_stays_closed_without_a_token(
    signup: Signup, admin: TestClient, app: FastAPI, tmp_path: Path
) -> None:
    room = Class(signup, admin, app, tmp_path)
    session = room.create()
    app.state.settings.recording_token = ""

    assert (
        room.teacher.post(
            f"/api/v1/internal/recordings/{room.room(session)}",
            content=b"x",
            headers={"X-Recording-Token": ""},
        ).status_code
        == 403
    )


def test_cancelling_a_session_tells_the_students_and_removes_the_video(
    signup: Signup, admin: TestClient, app: FastAPI, tmp_path: Path
) -> None:
    room = Class(signup, admin, app, tmp_path)
    session = room.create()
    assert room.record(session) == 204
    assert list(tmp_path.iterdir())

    assert room.teacher.delete(f"/api/v1/teacher/sessions/{session['id']}").status_code == 204

    assert not list(tmp_path.iterdir())
    assert room.student.get(f"/api/v1/courses/{room.course_id}/sessions").json() == []


def test_the_student_answers_the_invitation_and_the_teacher_sees_who_comes(
    signup: Signup, admin: TestClient, app: FastAPI, tmp_path: Path
) -> None:
    room = Class(signup, admin, app, tmp_path)
    session = room.create()
    coming = f"/api/v1/sessions/{session['id']}/response"
    follow = f"/api/v1/courses/{room.course_id}/sessions"
    second = signup("student", "second@example.com")
    second.post(f"/api/v1/courses/{room.course_id}/enroll", json={})
    outsider = signup("student", "outsider@example.com")

    assert room.student.get(follow).json()[0]["answer"] is None
    assert room.student.put(coming, json={"answer": "yes"}).json()["answer"] == "yes"
    assert second.put(coming, json={"answer": "no"}).status_code == 200
    assert room.student.put(coming, json={"answer": "no"}).json()["answer"] == "no"  # elle change
    assert room.student.put(coming, json={"answer": "maybe"}).status_code == 422
    assert outsider.put(coming, json={"answer": "yes"}).status_code == 404
    assert room.teacher.put(coming, json={"answer": "yes"}).status_code == 404

    teacher_view = room.teacher.get(room.url).json()[0]
    assert sorted(r["answer"] for r in teacher_view["responses"]) == ["no", "no"]
    assert (
        room.student.get(follow).json()[0]["responses"] == []
    )  # les autres réponses restent privées


def test_no_answer_after_the_session_is_over(
    signup: Signup, admin: TestClient, app: FastAPI, tmp_path: Path
) -> None:
    room = Class(signup, admin, app, tmp_path)
    session = room.create()
    room.move(-200)
    over = room.student.put(f"/api/v1/sessions/{session['id']}/response", json={"answer": "yes"})
    assert over.json()["error"]["code"] == "session_over"


def test_the_teacher_moves_a_session_and_everyone_is_told(
    signup: Signup, admin: TestClient, app: FastAPI, tmp_path: Path
) -> None:
    room = Class(signup, admin, app, tmp_path)
    session = room.create()
    edit = f"/api/v1/teacher/sessions/{session['id']}"
    intruder, _ = approved_teacher(signup, admin, "intruder@example.com")

    moved = room.teacher.patch(
        edit, json=body(hours=72, title="Nouveau titre", duration_minutes=90)
    )
    assert moved.status_code == 200, moved.text
    assert moved.json()["title"] == "Nouveau titre"
    assert moved.json()["meeting_url"] == session["meeting_url"]  # la salle ne change pas
    kinds = [n["type"] for n in room.student.get("/api/v1/notifications").json()["items"]]
    assert "class_session_changed" in kinds
    assert intruder.patch(edit, json=body()).status_code == 404
    past = room.teacher.patch(edit, json=body(hours=-3))
    assert past.json()["error"]["code"] == "session_in_the_past"
    room.move(-200)
    assert room.teacher.patch(edit, json=body()).json()["error"]["code"] == "session_over"


def test_the_teacher_deletes_the_video_of_a_session(
    signup: Signup, admin: TestClient, app: FastAPI, tmp_path: Path
) -> None:
    room = Class(signup, admin, app, tmp_path)
    session = room.create()
    url = f"/api/v1/teacher/sessions/{session['id']}/recording"
    assert room.teacher.delete(url).status_code == 404  # rien à supprimer
    room.record(session)

    assert room.student.delete(url).status_code == 403
    assert room.teacher.delete(url).status_code == 204
    assert list(tmp_path.iterdir()) == []
    assert room.teacher.get(room.url).json()[0]["has_recording"] is False
