import uuid
from datetime import UTC, datetime, timedelta

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import text

from tests.conftest import PASSWORD, Signup
from tests.helpers import approved_teacher, child_of
from tests.test_courses import published_course

CHOICE = {
    "type": "choice",
    "prompt": "1/2 + 1/2 ?",
    "choices": ["1", "2"],
    "answer": 0,
    "explanation": "Un tout.",
    "points": 2,
}
OPEN = {"type": "text", "prompt": "Expliquez.", "explanation": "Barème", "points": 3}


def payload(kind: str = "homework", **changes: object) -> dict[str, object]:
    base: dict[str, object] = {
        "kind": kind,
        "title": "Contrôle des fractions",
        "instructions": "",
        "due_at": (datetime.now(UTC) + timedelta(days=2)).isoformat(),
        "duration_minutes": 30 if kind == "exam" else None,
        "questions": [CHOICE, OPEN],
    }
    return {**base, **changes}


class Room:
    """Un cours publié, un élève inscrit et un devoir ou examen publié."""

    def __init__(self, signup: Signup, admin: TestClient, **kwargs: object) -> None:
        self.teacher, _ = approved_teacher(signup, admin)
        self.course_id, _ = published_course(self.teacher)
        self.student = signup("student")
        self.student.post(f"/api/v1/courses/{self.course_id}/enroll", json={})
        url = f"/api/v1/teacher/courses/{self.course_id}/assessments"
        created = self.teacher.post(url, json=payload(**kwargs))  # type: ignore[arg-type]
        assert created.status_code == 201, created.text
        self.id = created.json()["id"]
        self.manage = f"/api/v1/teacher/assessments/{self.id}"
        self.take = f"/api/v1/assessments/{self.id}"
        assert self.teacher.post(f"{self.manage}/publish", json={"published": True}).is_success


def move_due_date(app: FastAPI, hours: int) -> None:
    with app.state.engine.begin() as connection:
        due = datetime.now(UTC) + timedelta(hours=hours)
        connection.execute(text("UPDATE assessments SET due_at = :due"), {"due": due})


def test_a_published_assessment_can_still_be_edited(signup: Signup, admin: TestClient) -> None:
    room = Room(signup, admin)

    response = room.teacher.put(room.manage, json=payload(title="Autre titre"))

    assert response.status_code == 200
    assert room.teacher.get(room.manage).json()["title"] == "Autre titre"
    assert room.teacher.get(room.manage).json()["status"] == "published"


def test_questions_are_locked_once_a_student_has_started(signup: Signup, admin: TestClient) -> None:
    room = Room(signup, admin)
    room.student.post(f"{room.take}/submit", json={"answers": [0, "x"]})

    wording = room.teacher.put(room.manage, json=payload(title="Titre corrigé"))
    structure = room.teacher.put(room.manage, json=payload(questions=[CHOICE]))

    assert wording.status_code == 200
    assert structure.json()["error"]["code"] == "assessment_structure_locked"


def test_deleting_published_work_needs_a_confirmation(signup: Signup, admin: TestClient) -> None:
    room = Room(signup, admin)
    room.student.post(f"{room.take}/submit", json={"answers": [0, "x"]})

    refused = room.teacher.delete(room.manage)
    done = room.teacher.delete(f"{room.manage}?confirm=true")

    assert refused.json()["error"]["code"] == "confirmation_required"
    assert done.status_code == 204
    assert room.teacher.get(room.manage).status_code == 404


def test_the_teacher_sees_all_assessments_across_courses(signup: Signup, admin: TestClient) -> None:
    room = Room(signup, admin)
    room.student.post(f"{room.take}/submit", json={"answers": [0, "x"]})
    other = signup("teacher", "stranger@example.com")

    rows = room.teacher.get("/api/v1/teacher/assessments").json()

    assert len(rows) == 1
    assert rows[0]["id"] == room.id
    first = rows[0]
    assert (first["kind"], first["status"], first["questions"]) == ("homework", "published", 2)
    assert (rows[0]["points"], rows[0]["copies"], rows[0]["to_grade"]) == (5, 1, 1)
    assert rows[0]["course_title"]
    assert rows[0]["level"] and rows[0]["subject"]
    mine = room.student.get("/api/v1/my/assessments").json()[0]
    assert (mine["level"], mine["subject"]) == (rows[0]["level"], rows[0]["subject"])
    assert other.get("/api/v1/teacher/assessments").json() == []
    assert room.student.get("/api/v1/teacher/assessments").status_code == 403


def test_the_sheet_names_its_course_for_the_imported_images(
    signup: Signup, admin: TestClient
) -> None:
    room = Room(signup, admin)
    assert room.student.post(f"{room.take}/start").status_code == 200
    student_id = room.teacher.get(f"{room.manage}/submissions").json()[0]["student_id"]

    assert room.student.get(room.take).json()["course_id"] == room.course_id
    copy = room.teacher.get(f"{room.manage}/submissions/{student_id}")
    assert copy.status_code == 200 and copy.json()["course_id"] == room.course_id


def test_an_image_cited_only_by_an_exam_is_not_tidied_away(
    app: FastAPI, signup: Signup, admin: TestClient
) -> None:
    from sqlalchemy.orm import Session

    from app.modules.courses import images
    from app.modules.courses.models import LessonImage

    room = Room(signup, admin)
    with Session(app.state.engine) as db:
        cited = LessonImage(
            course_id=room.course_id, content_type="image/jpeg", size=3, data=b"abc"
        )
        lost = LessonImage(course_id=room.course_id, content_type="image/jpeg", size=3, data=b"xyz")
        db.add_all([cited, lost])
        db.commit()
        cited_id, lost_id = cited.id, lost.id
        db.execute(text("UPDATE lesson_images SET created_at = now() - interval '3 hours'"))
        db.commit()
    body = payload(questions=[{**OPEN, "prompt": f"Voir ![figure](img:{cited_id})"}])
    assert room.teacher.put(room.manage, json=body).is_success

    with Session(app.state.engine) as db:
        images.tidy(db, uuid.UUID(room.course_id))
        assert db.get(LessonImage, cited_id) is not None
        assert db.get(LessonImage, lost_id) is None


def test_only_enrolled_students_reach_it_without_the_answers(
    signup: Signup, admin: TestClient
) -> None:
    room = Room(signup, admin)
    outsider = signup("student", "other@example.com")

    seen = room.student.get(room.take)

    assert outsider.get(room.take).status_code == 404
    assert seen.json()["questions"][0]["prompt"] == "1/2 + 1/2 ?"
    assert "Un tout." not in seen.text and "Barème" not in seen.text
    assert room.student.get("/api/v1/my/assessments").json()[0]["status"] == "todo"
    notes = room.student.get("/api/v1/notifications").json()["items"]
    assert [n["type"] for n in notes] == ["homework_published"]


def test_choices_are_graded_by_code_and_text_by_the_teacher(
    signup: Signup, admin: TestClient
) -> None:
    room = Room(signup, admin)

    sent = room.student.post(f"{room.take}/submit", json={"answers": [0, "Deux moitiés."]})
    student_id = room.teacher.get(f"{room.manage}/submissions").json()[0]["student_id"]
    url = f"{room.manage}/submissions/{student_id}"
    too_much = room.teacher.post(f"{url}/grade", json={"points": {"1": 4}})
    graded = room.teacher.post(f"{url}/grade", json={"points": {"1": 2}, "feedback": "Bien"})

    assert sent.json()["status"] == "submitted" and sent.json()["mark"] is None
    assert too_much.status_code == 422
    assert graded.status_code == 200
    mine = room.student.get(room.take).json()
    assert (mine["status"], mine["mark"], mine["feedback"]) == ("graded", 16.0, "Bien")
    assert mine["corrections"] is None  # pas avant la date limite
    again = room.student.post(f"{room.take}/submit", json={"answers": [1, ""]})
    assert again.json()["error"]["code"] == "already_submitted"
    notes = room.student.get("/api/v1/notifications").json()["items"]
    assert notes[0]["type"] == "assessment_graded"


def test_corrections_appear_after_the_due_date(
    app: FastAPI, signup: Signup, admin: TestClient
) -> None:
    room = Room(signup, admin, questions=[CHOICE])
    room.student.post(f"{room.take}/submit", json={"answers": [0]})

    move_due_date(app, -1)
    mine = room.student.get(room.take).json()

    assert mine["mark"] == 20.0
    assert mine["corrections"] == [{"answer": 0, "explanation": "Un tout.", "awarded": 2}]


def test_an_exam_shows_its_questions_only_once_started(signup: Signup, admin: TestClient) -> None:
    room = Room(signup, admin, kind="exam")

    before = room.student.get(room.take).json()
    early = room.student.post(f"{room.take}/submit", json={"answers": [0, ""]})
    started = room.student.post(f"{room.take}/start").json()

    assert before["questions"] is None
    assert early.json()["error"]["code"] == "not_started"
    assert len(started["questions"]) == 2
    assert 1790 <= started["seconds_left"] <= 1800


def test_when_time_is_up_only_the_saved_answers_count(
    app: FastAPI, signup: Signup, admin: TestClient
) -> None:
    room = Room(signup, admin, kind="exam", questions=[CHOICE])
    room.student.post(f"{room.take}/start")
    room.student.put(f"{room.take}/answers", json={"answers": [0]})
    with app.state.engine.begin() as connection:
        past = datetime.now(UTC) - timedelta(hours=2)
        connection.execute(text("UPDATE submissions SET started_at = :t"), {"t": past})

    late = room.student.post(f"{room.take}/submit", json={"answers": [1]})

    assert late.json()["error"]["code"] == "already_submitted"
    assert room.student.get(room.take).json()["mark"] == 20.0
    restarted = room.student.post(f"{room.take}/start").json()
    assert restarted["status"] == "graded"


def test_after_the_due_date_it_is_missed(app: FastAPI, signup: Signup, admin: TestClient) -> None:
    room = Room(signup, admin)

    move_due_date(app, -1)
    response = room.student.post(f"{room.take}/start")

    assert response.json()["error"]["code"] == "assessment_closed"
    assert room.student.get("/api/v1/my/assessments").json()[0]["status"] == "missed"


def test_a_parent_follows_the_results_but_cannot_take_the_test(
    app: FastAPI, signup: Signup, admin: TestClient
) -> None:
    room = Room(signup, admin, questions=[CHOICE])
    parent = signup("parent")
    child_id = child_of(parent)
    enroll = f"/api/v1/courses/{room.course_id}/enroll"
    parent.post(enroll, json={"student_id": child_id})
    child = TestClient(app)
    login = child.post("/api/v1/auth/login", json={"identifier": "yassine", "password": PASSWORD})
    child.headers["X-CSRF-Token"] = login.json()["csrf_token"]
    child.post(f"{room.take}/submit", json={"answers": [1]})

    followed = parent.get("/api/v1/my/assessments").json()

    assert [(a["student_name"], a["status"], a["mark"]) for a in followed] == [
        ("yassine", "graded", 0.0)
    ]
    assert parent.post(f"{room.take}/start").status_code == 403
    assert signup("parent", "x@example.com").get("/api/v1/my/assessments").json() == []


def test_another_teacher_sees_nothing(signup: Signup, admin: TestClient) -> None:
    room = Room(signup, admin)
    intruder, _ = approved_teacher(signup, admin, "intruder@example.com")

    assert intruder.get(room.manage).status_code == 404
    assert intruder.get(f"{room.manage}/submissions").status_code == 404


def test_a_live_course_is_deleted_only_after_confirmation(
    signup: Signup, admin: TestClient
) -> None:
    room = Room(signup, admin)
    room.student.post(f"{room.take}/submit", json={"answers": [0, "x"]})
    course = f"/api/v1/teacher/courses/{room.course_id}"

    refused = room.teacher.delete(course)
    done = room.teacher.delete(f"{course}?confirm=true")

    assert refused.json()["error"]["code"] == "confirmation_required"
    assert done.status_code == 204
    assert room.student.get(room.take).status_code == 404
