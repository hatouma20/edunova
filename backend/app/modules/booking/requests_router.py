"""Demandes de séance : le parent (ou l'élève majeur) écrit à un enseignant, qui accepte ou refuse.

Accepter ne réserve rien : l'enseignant ouvre ensuite un créneau, que la famille réserve comme
d'habitude. Une seule demande en attente par élève et par enseignant.
"""

import uuid
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Request
from pydantic import BaseModel, StringConstraints
from sqlalchemy import ColumnElement, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, aliased

from app.core.errors import ApiError
from app.modules.booking import service
from app.modules.booking.models import SessionRequest
from app.modules.booking.router import Teacher, adult_age
from app.modules.notifications.service import notify
from app.modules.teachers.models import TeacherProfile
from app.modules.users.deps import CurrentUser, Db
from app.modules.users.models import ParentLink, User

router = APIRouter(tags=["booking"])

MAX_PENDING = 10  # demandes en attente d'un même demandeur


class RequestIn(BaseModel):
    teacher_id: uuid.UUID
    student_id: uuid.UUID | None = None
    subject: Annotated[str, StringConstraints(min_length=1, max_length=32)]
    message: Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)] = ""


class RequestOut(BaseModel):
    id: uuid.UUID
    status: str
    teacher_id: uuid.UUID
    teacher_name: str
    student_id: uuid.UUID
    student_name: str
    subject: str
    message: str
    created_at: datetime
    answered_at: datetime | None


def visible_to(user: User) -> ColumnElement[bool]:
    """Filtre unique de propriété : l'enseignant destinataire, l'élève et ses parents."""
    if user.role == "teacher":
        return SessionRequest.teacher_id == user.id
    children = select(ParentLink.child_id).where(ParentLink.parent_id == user.id)
    return or_(SessionRequest.student_id == user.id, SessionRequest.student_id.in_(children))


def listed(db: Session, user: User, request_id: uuid.UUID | None = None) -> list[RequestOut]:
    teacher, student = aliased(User), aliased(User)
    query = (
        select(SessionRequest, teacher.full_name, student.full_name)
        .join(teacher, teacher.id == SessionRequest.teacher_id)
        .join(student, student.id == SessionRequest.student_id)
        .where(visible_to(user))
        .order_by(SessionRequest.created_at.desc())
        .limit(100)
    )
    if request_id:
        query = query.where(SessionRequest.id == request_id)
    return [
        RequestOut(
            id=item.id,
            status=item.status,
            teacher_id=item.teacher_id,
            teacher_name=teacher_name,
            student_id=item.student_id,
            student_name=student_name,
            subject=item.subject,
            message=item.message,
            created_at=item.created_at,
            answered_at=item.answered_at,
        )
        for item, teacher_name, student_name in db.execute(query)
    ]


def own_request(db: Session, user: User, request_id: uuid.UUID) -> SessionRequest:
    item = db.scalar(
        select(SessionRequest)
        .where(SessionRequest.id == request_id, visible_to(user))
        .with_for_update()
    )
    if item is None:
        raise service.NOT_FOUND
    return item


def pending(item: SessionRequest) -> None:
    if item.status != "pending":
        raise ApiError(409, "request_closed", "This request has already been answered")


@router.get("/session-requests")
def my_requests(user: CurrentUser, db: Db) -> list[RequestOut]:
    return listed(db, user)


@router.post("/session-requests", status_code=201)
def ask(body: RequestIn, user: CurrentUser, request: Request, db: Db) -> RequestOut:
    student = service.resolve_student(db, user, body.student_id, adult_age(request))
    teacher = db.get(User, body.teacher_id)
    profile = db.get(TeacherProfile, body.teacher_id)
    if teacher is None or not teacher.is_active or profile is None or profile.status != "approved":
        raise service.NOT_FOUND
    if body.subject not in profile.subjects:
        raise ApiError(422, "invalid_subject", "This teacher does not teach this subject")
    if db.scalar(
        select(SessionRequest.id).where(
            SessionRequest.student_id == student.id,
            SessionRequest.teacher_id == teacher.id,
            SessionRequest.status == "pending",
        )
    ):
        raise ApiError(409, "already_requested", "A request to this teacher is already waiting")
    waiting = db.scalar(
        select(func.count()).where(
            SessionRequest.requester_id == user.id, SessionRequest.status == "pending"
        )
    )
    if (waiting or 0) >= MAX_PENDING:
        raise ApiError(409, "too_many_requests", "Too many requests are waiting for an answer")
    item = SessionRequest(
        student_id=student.id,
        requester_id=user.id,
        teacher_id=teacher.id,
        subject=body.subject,
        message=body.message,
    )
    db.add(item)
    db.flush()
    notify(db, [teacher.id], "session_requested", student=student.full_name, subject=body.subject)
    try:
        db.commit()
    except IntegrityError as error:  # deux envois simultanés : l'index unique tranche
        db.rollback()
        raise ApiError(
            409, "already_requested", "A request to this teacher is already waiting"
        ) from error
    return listed(db, user, item.id)[0]


def answer(item: SessionRequest, status: str) -> None:
    pending(item)
    item.status = status
    item.answered_at = datetime.now(UTC)


@router.post("/session-requests/{request_id}/accept")
def accept(request_id: uuid.UUID, teacher: Teacher, db: Db) -> RequestOut:
    item = own_request(db, teacher, request_id)
    answer(item, "accepted")
    notify(
        db, service.family_of(db, item.student_id), "request_accepted", teacher=teacher.full_name
    )
    db.commit()
    return listed(db, teacher, request_id)[0]


@router.post("/session-requests/{request_id}/decline")
def decline(request_id: uuid.UUID, teacher: Teacher, db: Db) -> RequestOut:
    item = own_request(db, teacher, request_id)
    answer(item, "declined")
    notify(
        db, service.family_of(db, item.student_id), "request_declined", teacher=teacher.full_name
    )
    db.commit()
    return listed(db, teacher, request_id)[0]


@router.post("/session-requests/{request_id}/cancel")
def cancel(request_id: uuid.UUID, user: CurrentUser, request: Request, db: Db) -> RequestOut:
    if user.role == "teacher":
        raise ApiError(403, "forbidden", "You are not allowed to do this")
    item = own_request(db, user, request_id)
    service.resolve_student(db, user, item.student_id, adult_age(request))
    answer(item, "cancelled")
    db.commit()
    return listed(db, user, request_id)[0]
