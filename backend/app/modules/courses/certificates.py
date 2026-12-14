"""Attestations de fin de cours : délivrées par le code, lues par l'élève et ses parents."""

import uuid

from fastapi import APIRouter
from sqlalchemy import Select, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.modules.courses.models import Certificate, Course, Lesson, LessonResult, Question
from app.modules.courses.schemas import CertificateOut
from app.modules.users.deps import CurrentUser, Db
from app.modules.users.models import ParentLink, User

PASS_PERCENT = 50  # soit 10/20
ADMIN_ROLES = {"admin", "super_admin"}
NOT_FOUND = ApiError(404, "not_found", "Not found")

router = APIRouter(tags=["courses"])


def issue_certificate(db: Session, course_id: uuid.UUID, student: User) -> None:
    """Tous les quiz du cours faits, avec la moyenne. Sans effet si elle existe déjà."""
    has_quiz = select(Question.id).where(Question.lesson_id == Lesson.id).exists()
    quizzes, done, average = db.execute(
        select(
            func.count(Lesson.id),
            func.count(LessonResult.lesson_id),
            func.avg(100.0 * LessonResult.score / func.nullif(LessonResult.total, 0)),
        )
        .outerjoin(
            LessonResult,
            (LessonResult.lesson_id == Lesson.id) & (LessonResult.student_id == student.id),
        )
        .where(Lesson.course_id == course_id, has_quiz)
    ).one()
    if not quizzes or done < quizzes or average is None or average < PASS_PERCENT:
        return
    title, teacher_name = db.execute(
        select(Course.title, User.full_name)
        .join(User, User.id == Course.teacher_id)
        .where(Course.id == course_id)
    ).one()
    db.execute(
        insert(Certificate)
        .values(
            student_id=student.id,
            course_id=course_id,
            student_name=student.full_name,
            course_title=title,
            teacher_name=teacher_name,
        )
        .on_conflict_do_nothing()
    )


def children_of(user: User) -> Select[uuid.UUID]:
    return select(ParentLink.child_id).where(ParentLink.parent_id == user.id)


@router.get("/my/certificates")
def my_certificates(user: CurrentUser, db: Db) -> list[CertificateOut]:
    owner = (
        Certificate.student_id.in_(children_of(user))
        if user.role == "parent"
        else Certificate.student_id == user.id
    )
    rows = db.scalars(select(Certificate).where(owner).order_by(Certificate.issued_at.desc()))
    return [CertificateOut.model_validate(row) for row in rows]


@router.get("/certificates/{certificate_id}")
def read_certificate(certificate_id: uuid.UUID, user: CurrentUser, db: Db) -> CertificateOut:
    certificate = db.get(Certificate, certificate_id)
    if certificate is None:
        raise NOT_FOUND
    allowed = (
        certificate.student_id == user.id
        or user.role in ADMIN_ROLES
        or db.scalar(children_of(user).where(ParentLink.child_id == certificate.student_id))
    )
    if not allowed:
        raise NOT_FOUND
    return CertificateOut.model_validate(certificate)
