"""Séances de classe : l'enseignant planifie, les inscrits reçoivent le lien puis la vidéo."""

import hmac
import re
import secrets
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

from fastapi import APIRouter, Header, Request
from fastapi.responses import FileResponse
from sqlalchemy import func, select

from app.core import meeting
from app.core.errors import ApiError
from app.modules.booking.models import Booking, TeacherSlot
from app.modules.booking.service import family_of, new_meeting_link
from app.modules.classroom.models import ClassSession, SessionResponse
from app.modules.classroom.schemas import ResponseIn, ResponseOut, SessionIn, SessionOut
from app.modules.courses.models import Course, Enrollment
from app.modules.courses.teacher_router import NOT_FOUND, Teacher, own_course
from app.modules.notifications.service import notify
from app.modules.users.deps import CurrentUser, Db
from app.modules.users.models import ParentLink, User

router = APIRouter(tags=["classroom"])
# Le lien est montré 30 minutes avant le début, pour que chacun puisse entrer à l'heure.
OPENS_BEFORE = timedelta(minutes=30)
MAX_RECORDING = 4 * 1024**3
ROOM = re.compile(r"^[a-z0-9][a-z0-9-]{3,59}$")


def now() -> datetime:
    return datetime.now(UTC)


def enrolled_students(db: Db, course_id: uuid.UUID) -> list[uuid.UUID]:
    return list(db.scalars(select(Enrollment.student_id).where(Enrollment.course_id == course_id)))


def audience(db: Db, course_id: uuid.UUID) -> list[uuid.UUID]:
    return [
        member for student in enrolled_students(db, course_id) for member in family_of(db, student)
    ]


def out(db: Db, session: ClassSession, user: User, *, show_link: bool) -> SessionOut:
    link = meeting.signed(
        db, session.meeting_url, name=user.full_name, moderator=user.role == "teacher"
    )
    answers = list(
        db.execute(
            select(SessionResponse.user_id, User.full_name, SessionResponse.answer)
            .join(User, User.id == SessionResponse.user_id)
            .where(SessionResponse.session_id == session.id)
            .order_by(User.full_name)
        )
    )
    mine = next((answer for who, _, answer in answers if who == user.id), None)
    return SessionOut(
        id=session.id,
        answer=mine,
        responses=(
            [ResponseOut(name=name, answer=answer) for _, name, answer in answers]
            if user.role == "teacher"
            else []
        ),
        course_id=session.course_id,
        title=session.title,
        starts_at=session.starts_at,
        ends_at=session.ends_at,
        meeting_url=link if show_link else None,
        has_recording=session.recording_file is not None,
    )


def link_is_open(session: ClassSession) -> bool:
    return session.starts_at - OPENS_BEFORE <= now() <= session.ends_at


def may_follow(db: Db, user: User, course_id: uuid.UUID) -> bool:
    """L'élève inscrit, ses parents, l'enseignant du cours."""
    course = db.get(Course, course_id)
    if course is None:
        return False
    if user.role == "teacher":
        return course.teacher_id == user.id
    people = [user.id]
    if user.role == "parent":
        people = list(
            db.scalars(select(ParentLink.child_id).where(ParentLink.parent_id == user.id))
        )
    query = select(Enrollment.student_id).where(
        Enrollment.course_id == course_id, Enrollment.student_id.in_(people)
    )
    return db.scalar(query.limit(1)) is not None


# --- L'enseignant -----------------------------------------------------------------------------


@router.get("/teacher/courses/{course_id}/sessions")
def teacher_list(course_id: uuid.UUID, teacher: Teacher, db: Db) -> list[SessionOut]:
    own_course(db, teacher, course_id)
    rows = db.scalars(
        select(ClassSession)
        .where(ClassSession.course_id == course_id)
        .order_by(ClassSession.starts_at.desc())
    )
    return [out(db, row, teacher, show_link=True) for row in rows]


@router.post("/teacher/courses/{course_id}/sessions", status_code=201)
def create(
    course_id: uuid.UUID, body: SessionIn, teacher: Teacher, db: Db, request: Request
) -> SessionOut:
    course = own_course(db, teacher, course_id)
    if body.starts_at < now() - timedelta(minutes=5):
        raise ApiError(422, "session_in_the_past", "The session must start in the future")
    link = new_meeting_link(request.app.state.settings.meeting_base_url)
    session = ClassSession(
        course_id=course.id,
        title=body.title,
        starts_at=body.starts_at,
        ends_at=body.starts_at + timedelta(minutes=body.duration_minutes),
        room=link.rsplit("/", 1)[-1].lower(),
        meeting_url=link,
    )
    db.add(session)
    # Chaque élève inscrit (et sa famille) est prévenu : le lien s'ouvre 30 minutes avant la séance.
    notify(
        db,
        audience(db, course.id),
        "class_session_new",
        title=body.title,
        course=course.title,
        at=session.starts_at.astimezone(UTC).isoformat(),
    )
    db.commit()
    return out(db, session, teacher, show_link=True)


@router.patch("/teacher/sessions/{session_id}")
def edit(session_id: uuid.UUID, body: SessionIn, teacher: Teacher, db: Db) -> SessionOut:
    """Change le titre ou l'horaire d'une séance à venir ; les inscrits sont prévenus."""
    session = db.get(ClassSession, session_id)
    if session is None:
        raise NOT_FOUND
    course = own_course(db, teacher, session.course_id)
    if session.ends_at <= now():
        raise ApiError(409, "session_over", "This session is over")
    if body.starts_at < now() - timedelta(minutes=5):
        raise ApiError(422, "session_in_the_past", "The session must start in the future")
    ends_at = body.starts_at + timedelta(minutes=body.duration_minutes)
    moved = (body.starts_at, ends_at) != (session.starts_at, session.ends_at)
    session.title, session.starts_at, session.ends_at = body.title, body.starts_at, ends_at
    if moved:
        notify(
            db,
            audience(db, course.id),
            "class_session_changed",
            title=body.title,
            course=course.title,
            at=body.starts_at.astimezone(UTC).isoformat(),
        )
    db.commit()
    return out(db, session, teacher, show_link=True)


@router.delete("/teacher/sessions/{session_id}/recording", status_code=204)
def delete_recording(session_id: uuid.UUID, teacher: Teacher, db: Db, request: Request) -> None:
    session = db.get(ClassSession, session_id)
    if session is None or not session.recording_file:
        raise NOT_FOUND
    own_course(db, teacher, session.course_id)
    folder = Path(request.app.state.settings.recordings_dir)
    (folder / session.recording_file).unlink(missing_ok=True)
    session.recording_file = session.recording_size = None
    db.commit()


@router.delete("/teacher/sessions/{session_id}", status_code=204)
def cancel(session_id: uuid.UUID, teacher: Teacher, db: Db, request: Request) -> None:
    session = db.get(ClassSession, session_id)
    if session is None:
        raise NOT_FOUND
    course = own_course(db, teacher, session.course_id)
    if session.recording_file:
        folder = Path(request.app.state.settings.recordings_dir)
        (folder / session.recording_file).unlink(missing_ok=True)
    if session.ends_at > now():
        notify(
            db,
            audience(db, course.id),
            "class_session_cancelled",
            title=session.title,
            course=course.title,
            at=session.starts_at.astimezone(UTC).isoformat(),
        )
    db.delete(session)
    db.commit()


# --- Les élèves et leurs parents ------------------------------------------------------------------


@router.get("/courses/{course_id}/sessions")
def follower_list(course_id: uuid.UUID, user: CurrentUser, db: Db) -> list[SessionOut]:
    if not may_follow(db, user, course_id):
        raise NOT_FOUND
    rows = db.scalars(
        select(ClassSession)
        .where(ClassSession.course_id == course_id)
        .order_by(ClassSession.starts_at.desc())
    )
    return [
        out(db, row, user, show_link=user.role == "teacher" or link_is_open(row)) for row in rows
    ]


@router.put("/sessions/{session_id}/response")
def respond(session_id: uuid.UUID, body: ResponseIn, user: CurrentUser, db: Db) -> SessionOut:
    """« Je participe » ou « Je ne viens pas » : réponse de l'élève ou de son parent."""
    session = db.get(ClassSession, session_id)
    if session is None or user.role == "teacher" or not may_follow(db, user, session.course_id):
        raise NOT_FOUND
    if session.ends_at <= now():
        raise ApiError(409, "session_over", "This session is over")
    existing = db.get(SessionResponse, (session.id, user.id))
    if existing:
        existing.answer = body.answer
    else:
        db.add(SessionResponse(session_id=session.id, user_id=user.id, answer=body.answer))
    db.commit()
    return out(db, session, user, show_link=link_is_open(session))


@router.get("/sessions/{session_id}/recording")
def watch(session_id: uuid.UUID, user: CurrentUser, db: Db, request: Request) -> FileResponse:
    session = db.get(ClassSession, session_id)
    if session is None or not session.recording_file or not may_follow(db, user, session.course_id):
        raise NOT_FOUND
    folder = Path(request.app.state.settings.recordings_dir)
    path = folder / session.recording_file
    if not path.is_file():
        raise NOT_FOUND
    return FileResponse(
        path, media_type="video/mp4", headers={"Cache-Control": "private, no-store"}
    )


# --- L'enregistreur (Jibri) ---


@router.post("/internal/recordings/{room}", status_code=204)
async def receive_recording(
    room: str,
    request: Request,
    db: Db,
    x_recording_token: str = Header(default=""),
) -> None:
    """Reçoit la vidéo d'une salle en fin de séance. Fermé tant qu'aucun jeton n'est réglé."""
    settings = request.app.state.settings
    expected = settings.recording_token
    if not expected or not hmac.compare_digest(x_recording_token.encode(), expected.encode()):
        raise ApiError(403, "forbidden", "Forbidden")
    room = room.lower()
    if not ROOM.match(room):
        raise NOT_FOUND
    session = db.scalar(select(ClassSession).where(ClassSession.room == room))
    # Sinon c'est la salle d'une séance individuelle (créneau de l'enseignant).
    slot = (
        None
        if session
        else db.scalar(
            select(TeacherSlot).where(
                func.lower(TeacherSlot.meeting_url).like(f"%/{room}"),
                TeacherSlot.cancelled_at.is_(None),
            )
        )
    )
    target = session or slot
    if target is None:
        raise NOT_FOUND
    folder = Path(settings.recordings_dir)
    folder.mkdir(parents=True, exist_ok=True)
    name = f"{'slot-' if slot else ''}{target.id}-{secrets.token_hex(4)}.mp4"
    size = 0
    try:
        with open(folder / name, "wb") as handle:
            async for chunk in request.stream():
                size += len(chunk)
                if size > MAX_RECORDING:
                    raise ApiError(413, "too_large", "Recording too large")
                handle.write(chunk)
    except ApiError:
        (folder / name).unlink(missing_ok=True)
        raise
    if size == 0:
        (folder / name).unlink(missing_ok=True)
        raise ApiError(422, "empty_recording", "Empty recording")
    previous = target.recording_file
    target.recording_file = name
    target.recording_size = size
    if previous:
        (folder / previous).unlink(missing_ok=True)
    elif session:
        course = db.get(Course, session.course_id)
        notify(
            db,
            audience(db, session.course_id),
            "class_recording_ready",
            title=session.title,
            course=course.title if course else "",
        )
    elif slot:
        booked = db.scalars(
            select(Booking.student_id).where(
                Booking.slot_id == slot.id, Booking.status == "confirmed"
            )
        ).all()
        family = {person for student in booked for person in family_of(db, student)}
        notify(db, family, "recording_ready", at=slot.starts_at.astimezone(UTC).isoformat())
    db.commit()
