import uuid
from typing import Annotated

from fastapi import APIRouter, Query, Request
from sqlalchemy import or_, select
from sqlalchemy.dialects.postgresql import insert

from app.core.errors import ApiError
from app.core.search import ESCAPE, contains
from app.modules.booking.service import resolve_student
from app.modules.courses import service
from app.modules.courses.certificates import issue_certificate
from app.modules.courses.models import Course, Enrollment, Lesson, LessonResult
from app.modules.courses.schemas import (
    AttachmentOut,
    Correction,
    CourseOut,
    EnrollIn,
    LessonOut,
    Progress,
    PublicQuestion,
    ResultOut,
    SubmitIn,
)
from app.modules.users.deps import CurrentUser, Db
from app.modules.users.models import ADMIN_ROLES, ParentLink, User

router = APIRouter(tags=["courses"])
NOT_FOUND = ApiError(404, "not_found", "Not found")


@router.get("/courses")
def catalogue(
    db: Db,
    subject: str | None = None,
    level: str | None = None,
    track: str | None = None,
    language: str | None = None,
    q: Annotated[str | None, Query(max_length=80)] = None,
    page: Annotated[int, Query(ge=1, le=10_000)] = 1,
) -> list[CourseOut]:
    filters = service.publicly_visible()
    for column, value in ((Course.subject, subject), (Course.level, level)):
        if value:
            filters.append(column == value)
    if track:
        # Les cours sans filière valent pour toutes les filières.
        filters.append(or_(Course.track.is_(None), Course.track == track))
    if language:
        filters.append(Course.language == language)
    if q and q.strip():
        like = contains(q)
        filters.append(
            or_(
                Course.title.ilike(like, escape=ESCAPE),
                Course.description.ilike(like, escape=ESCAPE),
            )
        )
    return service.courses_out(db, *filters, page=page)


@router.get("/courses/{course_id}")
def course_outline(course_id: uuid.UUID, db: Db) -> CourseOut:
    found = service.courses_out(db, Course.id == course_id, *service.publicly_visible())
    if not found:
        raise NOT_FOUND
    return found[0]


@router.post("/courses/{course_id}/enroll", status_code=204)
def enroll(
    course_id: uuid.UUID, body: EnrollIn, user: CurrentUser, request: Request, db: Db
) -> None:
    course_outline(course_id, db)
    if user.role == "student" and body.student_id in (None, user.id):
        student: User = user  # apprendre n'exige pas d'être majeur
    else:
        student = resolve_student(db, user, body.student_id, request.app.state.settings.adult_age)
    db.execute(
        insert(Enrollment)
        .values(course_id=course_id, student_id=student.id)
        .on_conflict_do_nothing()
    )
    db.commit()


@router.get("/my/courses")
def followed_courses(user: CurrentUser, db: Db) -> list[Progress]:
    if user.role == "parent":
        children = select(ParentLink.child_id).where(ParentLink.parent_id == user.id)
        return service.progress(db, Enrollment.student_id.in_(children))
    return service.progress(db, Enrollment.student_id == user.id)


def child_enrolled(db: Db, course_id: uuid.UUID, user: User) -> bool:
    """Un parent peut lire ce que son enfant suit, pour l'accompagner ou le signaler."""
    if user.role != "parent":
        return False
    query = (
        select(Enrollment.course_id)
        .join(ParentLink, ParentLink.child_id == Enrollment.student_id)
        .where(ParentLink.parent_id == user.id, Enrollment.course_id == course_id)
    )
    return db.scalar(query.limit(1)) is not None


def readable_course(db: Db, user: User, course_id: uuid.UUID) -> Course:
    """Élève inscrit ou son parent, auteur ou administrateur. Sinon le cours « n'existe pas »."""
    course = db.get(Course, course_id)
    if course is None:
        raise NOT_FOUND
    if course.teacher_id == user.id or user.role in ADMIN_ROLES:
        return course
    teacher = db.get(User, course.teacher_id)
    available = course.status == "published" and teacher is not None and teacher.is_active
    if available and (
        service.is_enrolled(db, course.id, user.id) or child_enrolled(db, course.id, user)
    ):
        return course
    raise NOT_FOUND


def readable_lesson(db: Db, user: User, lesson_id: uuid.UUID) -> Lesson:
    lesson = db.get(Lesson, lesson_id)
    if lesson is None:
        raise NOT_FOUND
    readable_course(db, user, lesson.course_id)
    return lesson


@router.get("/lessons/{lesson_id}")
def read_lesson(lesson_id: uuid.UUID, user: CurrentUser, db: Db) -> LessonOut:
    lesson = readable_lesson(db, user, lesson_id)
    return LessonOut(
        id=lesson.id,
        course_id=lesson.course_id,
        title=lesson.title,
        content=lesson.content,
        video_url=lesson.video_url,
        questions=[PublicQuestion(prompt=q.prompt, choices=q.choices) for q in lesson.questions],
        attachments=[AttachmentOut.model_validate(item) for item in lesson.attachments],
    )


@router.post("/lessons/{lesson_id}/submit")
def submit(lesson_id: uuid.UUID, body: SubmitIn, user: CurrentUser, db: Db) -> ResultOut:
    """Correction déterministe : aucune IA n'intervient."""
    lesson = readable_lesson(db, user, lesson_id)
    if len(body.answers) != len(lesson.questions):
        raise ApiError(422, "validation_error", "Answer every question")
    corrections = [
        Correction(correct=given == q.answer, answer=q.answer, explanation=q.explanation)
        for q, given in zip(lesson.questions, body.answers, strict=True)
    ]
    score, total = sum(c.correct for c in corrections), len(corrections)
    if service.is_enrolled(db, lesson.course_id, user.id):
        statement = insert(LessonResult).values(
            lesson_id=lesson.id, student_id=user.id, score=score, total=total
        )
        db.execute(
            statement.on_conflict_do_update(
                index_elements=["lesson_id", "student_id"],
                set_={"score": score, "total": total},
                where=LessonResult.score < score,
            )
        )
        issue_certificate(db, lesson.course_id, user)
        db.commit()
    return ResultOut(score=score, total=total, corrections=corrections)
