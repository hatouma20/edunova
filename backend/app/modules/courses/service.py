import uuid

from sqlalchemy import ColumnElement, func, select
from sqlalchemy.orm import Session, selectinload

from app.modules.courses.models import Course, Enrollment, Lesson, LessonResult
from app.modules.courses.schemas import CourseOut, LessonTitle, Progress
from app.modules.teachers.models import TeacherProfile
from app.modules.users.models import User

PAGE_SIZE = 24  # catalogue public ; l'écran affiche « suivant » quand la page est pleine


def courses_out(
    db: Session, *filters: ColumnElement[bool], page: int | None = None
) -> list[CourseOut]:
    """Toutes les lignes, ou seulement la page demandée."""
    query = (
        select(Course, User.full_name)
        .join(User, User.id == Course.teacher_id)
        .where(*filters)
        .options(selectinload(Course.lessons))
        .order_by(Course.created_at.desc(), Course.id)
    )
    if page is not None:
        query = query.offset((page - 1) * PAGE_SIZE).limit(PAGE_SIZE)
    rows = db.execute(query)
    return [
        CourseOut(
            id=course.id,
            title=course.title,
            description=course.description,
            subject=course.subject,
            level=course.level,
            track=course.track,
            language=course.language,
            status=course.status,
            teacher_name=teacher_name,
            blocked_note=course.blocked_note,
            lessons=[LessonTitle(id=item.id, title=item.title) for item in course.lessons],
        )
        for course, teacher_name in rows
    ]


def publicly_visible() -> list[ColumnElement[bool]]:
    approved = select(TeacherProfile.user_id).where(TeacherProfile.status == "approved")
    return [Course.status == "published", Course.teacher_id.in_(approved), User.is_active.is_(True)]


def progress(db: Session, *filters: ColumnElement[bool]) -> list[Progress]:
    """Une ligne par inscription ; la moyenne porte sur les leçons avec quiz."""
    lessons = (
        select(func.count())
        .where(Lesson.course_id == Course.id)
        .correlate(Course)
        .scalar_subquery()
    )
    rows = db.execute(
        select(
            Course.id,
            Course.title,
            Course.subject,
            User.id,
            User.full_name,
            lessons,
            func.count(LessonResult.lesson_id),
            func.avg(100.0 * LessonResult.score / func.nullif(LessonResult.total, 0)),
        )
        .select_from(Enrollment)
        .join(Course, Course.id == Enrollment.course_id)
        .join(User, User.id == Enrollment.student_id)
        .outerjoin(Lesson, Lesson.course_id == Course.id)
        .outerjoin(
            LessonResult,
            (LessonResult.lesson_id == Lesson.id) & (LessonResult.student_id == User.id),
        )
        .where(*filters)
        .group_by(Course.id, User.id)
        .order_by(Course.title, User.full_name)
    )
    return [
        Progress(
            course_id=course_id,
            title=title,
            subject=subject,
            student_id=student_id,
            student_name=name,
            lessons=total,
            completed=done,
            average=None if average is None else round(float(average)),
        )
        for course_id, title, subject, student_id, name, total, done, average in rows
    ]


def is_enrolled(db: Session, course_id: uuid.UUID, student_id: uuid.UUID) -> bool:
    return db.get(Enrollment, (course_id, student_id)) is not None
