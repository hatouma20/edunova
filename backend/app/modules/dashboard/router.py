"""Chiffres des tableaux de bord de l'enseignant et de l'administration.

Tout est recalculé à chaque lecture depuis les données existantes : rien n'est stocké.
Le tableau de bord de l'élève et celui du parent s'appuient sur les routes `/my/*`.
"""

import uuid
from collections.abc import Iterable
from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import func, select

from app.modules.assessments import service as assessments
from app.modules.assessments.models import Assessment, Submission
from app.modules.booking import service as bookings
from app.modules.booking.models import Booking, Review, TeacherSlot
from app.modules.booking.schemas import BookingOut
from app.modules.courses.models import Course, Enrollment, Lesson, LessonResult
from app.modules.moderation.models import Report
from app.modules.teachers import roster
from app.modules.teachers.models import TeacherProfile
from app.modules.users.deps import Db, require_role
from app.modules.users.models import ADMIN_ROLES, User

router = APIRouter(prefix="/dashboard", tags=["dashboard"])
Teacher = Annotated[User, Depends(require_role("teacher"))]
Admin = Annotated[User, Depends(require_role(*ADMIN_ROLES))]


class CourseLine(BaseModel):
    id: uuid.UUID
    title: str
    subject: str
    status: str
    blocked: bool
    lessons: int
    students: int


class GradingLine(BaseModel):
    assessment_id: uuid.UUID
    title: str
    course_title: str
    copies: int


class Pupil(BaseModel):
    id: uuid.UUID
    name: str


class TeacherDashboard(BaseModel):
    profile_status: str | None
    courses_published: int
    courses_draft: int
    courses_blocked: int
    lessons: int
    students: int
    pupils: list[Pupil]  # quelques élèves, pour le tableau de bord
    copies_to_grade: int
    assessments_open: int
    open_reports: int
    pending_bookings: int
    sessions_month: int
    income_month_millimes: int
    rating: float | None
    reviews: int
    next_sessions: list[BookingOut]
    top_courses: list[CourseLine]
    grading: list[GradingLine]
    enrollments_14d: list[int]  # inscriptions à vos cours par jour, du plus ancien au plus récent


class RecentUser(BaseModel):
    id: uuid.UUID
    full_name: str
    role: str
    created_at: datetime


class AdminDashboard(BaseModel):
    users: dict[str, int]
    users_suspended: int
    users_new_week: int
    courses_published: int
    courses_draft: int
    courses_blocked: int
    lessons: int
    enrollments: int
    quizzes_taken: int
    profiles_pending: int
    open_reports: int
    bookings_upcoming: int
    bookings_pending: int
    recent_users: list[RecentUser]
    signups_14d: list[int]  # comptes créés par jour, du plus ancien au plus récent
    top_courses: list[CourseLine]  # cours publiés les plus suivis


DAYS = 14


def per_day(moments: Iterable[datetime], now: datetime) -> list[int]:
    """Nombre d'événements par jour (UTC) sur les DAYS derniers jours, aujourd'hui compris."""
    today = now.date()
    counts = [0] * DAYS
    for moment in moments:
        age = (today - moment.astimezone(UTC).date()).days
        if 0 <= age < DAYS:
            counts[DAYS - 1 - age] += 1
    return counts


def since(now: datetime) -> datetime:
    return (now - timedelta(days=DAYS - 1)).replace(hour=0, minute=0, second=0, microsecond=0)


def count(db: Db, query) -> int:  # type: ignore[no-untyped-def]
    return db.scalar(select(func.count()).select_from(query.subquery())) or 0


@router.get("/teacher")
def teacher_dashboard(teacher: Teacher, db: Db) -> TeacherDashboard:
    now = datetime.now(UTC)
    mine = Course.teacher_id == teacher.id
    my_courses = select(Course.id).where(mine)
    states = dict(
        db.execute(
            select(Course.status, func.count())
            .where(mine, Course.blocked_note.is_(None))
            .group_by(Course.status)
        ).all()
    )
    rows = db.execute(
        select(
            Course,
            func.count(func.distinct(Lesson.id)),
            func.count(func.distinct(Enrollment.student_id)),
        )
        .outerjoin(Lesson, Lesson.course_id == Course.id)
        .outerjoin(Enrollment, Enrollment.course_id == Course.id)
        .where(mine)
        .group_by(Course.id)
    ).all()
    taught = sorted(rows, key=lambda row: (-row[2], row[0].title))

    to_grade = 0
    open_assessments = 0
    queue: list[GradingLine] = []
    rows_a = db.execute(
        select(Assessment, Course.title)
        .outerjoin(Course, Course.id == Assessment.course_id)
        .where(Assessment.teacher_id == teacher.id)
        .order_by(Assessment.due_at)
    ).all()
    for assessment, course_title in rows_a:
        if assessment.status == "published" and assessment.due_at > now:
            open_assessments += 1
        waiting = sum(
            1
            for copy in db.scalars(
                select(Submission).where(Submission.assessment_id == assessment.id)
            )
            if copy.submitted_at is not None and assessments.mark_of(assessment, copy) is None
        )
        to_grade += waiting
        if waiting:
            queue.append(
                GradingLine(
                    assessment_id=assessment.id,
                    title=assessment.title,
                    course_title=course_title or "",
                    copies=waiting,
                )
            )

    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    sessions_month, income_month = db.execute(
        select(func.count(), func.coalesce(func.sum(Booking.price_millimes), 0))
        .join(TeacherSlot, TeacherSlot.id == Booking.slot_id)
        .where(
            TeacherSlot.teacher_id == teacher.id,
            Booking.status == "confirmed",
            TeacherSlot.ends_at <= now,
            TeacherSlot.starts_at >= month_start,
        )
    ).one()
    ratings = db.execute(
        select(func.avg(Review.rating), func.count())
        .join(Booking, Booking.id == Review.booking_id)
        .join(TeacherSlot, TeacherSlot.id == Booking.slot_id)
        .where(TeacherSlot.teacher_id == teacher.id)
    ).one()
    upcoming = sorted(
        (
            item
            for item in bookings.list_bookings(db, teacher)
            if item.status in ("pending", "confirmed") and item.starts_at > now
        ),
        key=lambda item: item.starts_at,
    )
    profile = db.scalar(select(TeacherProfile.status).where(TeacherProfile.user_id == teacher.id))
    pupils = roster.roster(db, teacher.id)
    return TeacherDashboard(
        profile_status=profile,
        courses_published=states.get("published", 0),
        courses_draft=states.get("draft", 0),
        courses_blocked=count(db, select(Course.id).where(mine, Course.blocked_note.is_not(None))),
        lessons=sum(row[1] for row in taught),
        students=len(pupils),
        pupils=[Pupil(id=line.id, name=line.full_name) for line in pupils[:8]],
        copies_to_grade=to_grade,
        assessments_open=open_assessments,
        open_reports=count(
            db, select(Report.id).where(Report.course_id.in_(my_courses), Report.status == "open")
        ),
        sessions_month=sessions_month,
        income_month_millimes=int(income_month),
        pending_bookings=sum(1 for item in upcoming if item.status == "pending"),
        rating=round(float(ratings[0]), 1) if ratings[0] is not None else None,
        reviews=ratings[1],
        next_sessions=upcoming[:4],
        grading=queue[:5],
        enrollments_14d=per_day(
            db.scalars(
                select(Enrollment.created_at).where(
                    Enrollment.course_id.in_(my_courses), Enrollment.created_at >= since(now)
                )
            ),
            now,
        ),
        top_courses=[
            CourseLine(
                id=course.id,
                title=course.title,
                subject=course.subject,
                status=course.status,
                blocked=course.blocked_note is not None,
                lessons=lessons,
                students=students,
            )
            for course, lessons, students in taught[:5]
        ],
    )


@router.get("/admin")
def admin_dashboard(_: Admin, db: Db) -> AdminDashboard:
    now = datetime.now(UTC)
    per_role = dict(db.execute(select(User.role, func.count()).group_by(User.role)).all())
    states = dict(
        db.execute(
            select(Course.status, func.count())
            .where(Course.blocked_note.is_(None))
            .group_by(Course.status)
        ).all()
    )
    recent = db.scalars(select(User).order_by(User.created_at.desc(), User.id).limit(5))
    upcoming = (
        select(Booking.id)
        .join(TeacherSlot, TeacherSlot.id == Booking.slot_id)
        .where(TeacherSlot.starts_at > now, Booking.status.in_(("pending", "confirmed")))
    )
    followed = (
        select(Course, func.count(Enrollment.student_id).label("students"))
        .join(Enrollment, Enrollment.course_id == Course.id, isouter=True)
        .where(Course.status == "published", Course.blocked_note.is_(None))
        .group_by(Course.id)
        .order_by(func.count(Enrollment.student_id).desc(), Course.title, Course.id)
        .limit(4)
    )
    return AdminDashboard(
        users={
            role: per_role.get(role, 0)
            for role in ("student", "parent", "teacher", "admin", "super_admin")
        },
        users_suspended=count(db, select(User.id).where(User.is_active.is_(False))),
        users_new_week=count(db, select(User.id).where(User.created_at > now - timedelta(days=7))),
        courses_published=states.get("published", 0),
        courses_draft=states.get("draft", 0),
        courses_blocked=count(db, select(Course.id).where(Course.blocked_note.is_not(None))),
        lessons=count(db, select(Lesson.id)),
        enrollments=count(db, select(Enrollment.student_id)),
        quizzes_taken=count(db, select(LessonResult.lesson_id)),
        profiles_pending=count(
            db, select(TeacherProfile.user_id).where(TeacherProfile.status == "pending")
        ),
        open_reports=count(db, select(Report.id).where(Report.status == "open")),
        bookings_upcoming=count(db, upcoming),
        bookings_pending=count(db, upcoming.where(Booking.status == "pending")),
        recent_users=[
            RecentUser(
                id=user.id, full_name=user.full_name, role=user.role, created_at=user.created_at
            )
            for user in recent
        ],
        signups_14d=per_day(
            db.scalars(select(User.created_at).where(User.created_at >= since(now))), now
        ),
        top_courses=[
            CourseLine(
                id=course.id,
                title=course.title,
                subject=course.subject,
                status=course.status,
                blocked=False,
                lessons=count(db, select(Lesson.id).where(Lesson.course_id == course.id)),
                students=students,
            )
            for course, students in db.execute(followed).all()
        ],
    )
