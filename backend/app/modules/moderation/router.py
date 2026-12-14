"""Signalement des leçons et retrait des cours. Aucune décision n'est automatique."""

import uuid
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel, StringConstraints, model_validator
from sqlalchemy import select, update

from app.core.errors import ApiError
from app.modules.courses.models import Course
from app.modules.courses.router import readable_lesson
from app.modules.moderation.models import Report
from app.modules.notifications.service import notify
from app.modules.users import service
from app.modules.users.deps import CurrentUser, Db, require_role
from app.modules.users.models import ADMIN_ROLES, User

router = APIRouter(tags=["moderation"])
Admin = Annotated[User, Depends(require_role(*ADMIN_ROLES))]
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=500)]
NOT_FOUND = ApiError(404, "not_found", "Not found")


class ReportIn(BaseModel):
    reason: Text


class DecisionIn(BaseModel):
    block: bool
    note: Text | None = None

    @model_validator(mode="after")
    def a_block_is_explained(self) -> "DecisionIn":
        if self.block and not self.note:
            raise ValueError("Say why the course is taken down")
        return self


class ReportOut(BaseModel):
    id: uuid.UUID
    reason: str
    course_id: uuid.UUID
    course_title: str
    lesson_id: uuid.UUID | None
    lesson_title: str
    teacher_name: str
    reporter_role: str
    created_at: datetime


class BlockedOut(BaseModel):
    course_id: uuid.UUID
    title: str
    teacher_name: str
    note: str


class ModerationOut(BaseModel):
    open: list[ReportOut]
    blocked: list[BlockedOut]


@router.post("/lessons/{lesson_id}/report", status_code=204)
def report_lesson(lesson_id: uuid.UUID, body: ReportIn, user: CurrentUser, db: Db) -> None:
    lesson = readable_lesson(db, user, lesson_id)
    course = db.get_one(Course, lesson.course_id)
    if course.teacher_id == user.id:
        raise ApiError(403, "forbidden", "You are not allowed to do this")
    already = select(Report.id).where(
        Report.lesson_id == lesson_id, Report.reporter_id == user.id, Report.status == "open"
    )
    if db.scalar(already.limit(1)):
        return
    db.add(
        Report(
            course_id=course.id,
            lesson_id=lesson.id,
            lesson_title=lesson.title,
            reporter_id=user.id,
            reason=body.reason,
        )
    )
    admins = db.scalars(select(User.id).where(User.role.in_(ADMIN_ROLES), User.is_active))
    notify(db, admins, "content_reported", title=lesson.title)
    db.commit()


@router.get("/admin/reports")
def reports(_: Admin, db: Db) -> ModerationOut:
    teacher = User.__table__.alias("teacher")
    rows = db.execute(
        select(Report, Course.title, teacher.c.full_name, User.role)
        .join(Course, Course.id == Report.course_id)
        .join(teacher, teacher.c.id == Course.teacher_id)
        .join(User, User.id == Report.reporter_id)
        .where(Report.status == "open")
        .order_by(Report.created_at, Report.id)
        .limit(100)
    )
    blocked = db.execute(
        select(Course.id, Course.title, User.full_name, Course.blocked_note)
        .join(User, User.id == Course.teacher_id)
        .where(Course.blocked_note.is_not(None))
        .order_by(Course.title)
        .limit(100)
    )
    return ModerationOut(
        open=[
            ReportOut(
                id=report.id,
                reason=report.reason,
                course_id=report.course_id,
                course_title=course_title,
                lesson_id=report.lesson_id,
                lesson_title=report.lesson_title,
                teacher_name=teacher_name,
                reporter_role=role,
                created_at=report.created_at,
            )
            for report, course_title, teacher_name, role in rows
        ],
        blocked=[
            BlockedOut(course_id=course_id, title=title, teacher_name=name, note=note)
            for course_id, title, name, note in blocked
        ],
    )


@router.post("/admin/reports/{report_id}", status_code=204)
def decide(report_id: uuid.UUID, body: DecisionIn, admin: Admin, db: Db) -> None:
    report = db.get(Report, report_id)
    if report is None or report.status != "open":
        raise NOT_FOUND
    if not body.block:
        report.status = "closed"
        service.audit(db, "admin.report_dismissed", admin.id, str(report.id))
        db.commit()
        return
    course = db.get_one(Course, report.course_id)
    course.status = "draft"
    course.blocked_note = body.note
    db.execute(update(Report).where(Report.course_id == course.id).values(status="closed"))
    notify(db, [course.teacher_id], "course_blocked", title=course.title)
    service.audit(db, "admin.course_blocked", admin.id, str(course.id))
    db.commit()


@router.delete("/admin/courses/{course_id}/block", status_code=204)
def lift_block(course_id: uuid.UUID, admin: Admin, db: Db) -> None:
    course = db.get(Course, course_id)
    if course is None or course.blocked_note is None:
        raise NOT_FOUND
    course.blocked_note = None
    notify(db, [course.teacher_id], "course_unblocked", title=course.title)
    service.audit(db, "admin.course_unblocked", admin.id, str(course.id))
    db.commit()
