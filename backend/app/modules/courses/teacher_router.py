import uuid
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import func, select

from app.core.errors import ApiError
from app.modules.assessments.models import Assessment, Submission
from app.modules.courses import service
from app.modules.courses.models import Course, Enrollment, Lesson, Question
from app.modules.courses.schemas import (
    AttachmentOut,
    CourseIn,
    CourseOut,
    LessonEdit,
    LessonIn,
    LessonTitle,
    Progress,
    PublishIn,
    QuestionIn,
)
from app.modules.moderation.models import Report
from app.modules.teachers.models import TeacherProfile
from app.modules.users.deps import Db, require_role
from app.modules.users.models import User

router = APIRouter(prefix="/teacher", tags=["courses"])
Teacher = Annotated[User, Depends(require_role("teacher"))]
NOT_FOUND = ApiError(404, "not_found", "Not found")


def own_course(db: Db, teacher: User, course_id: uuid.UUID) -> Course:
    course = db.get(Course, course_id)
    if course is None or course.teacher_id != teacher.id:
        raise NOT_FOUND
    return course


BLOCKED = ApiError(409, "course_blocked", "The administration took this course down")


def own_lesson(db: Db, teacher: User, lesson_id: uuid.UUID) -> Lesson:
    lesson = db.get(Lesson, lesson_id)
    if lesson is None:
        raise NOT_FOUND
    own_course(db, teacher, lesson.course_id)
    return lesson


def fill(lesson: Lesson, body: LessonIn) -> None:
    data = body.model_dump(mode="json", exclude={"questions"})
    for field, value in data.items():
        setattr(lesson, field, value)
    lesson.questions = [
        Question(position=index, **question.model_dump())
        for index, question in enumerate(body.questions)
    ]


@router.get("/courses")
def my_courses(teacher: Teacher, db: Db) -> list[CourseOut]:
    return service.courses_out(db, Course.teacher_id == teacher.id)


@router.post("/courses", status_code=201)
def create_course(body: CourseIn, teacher: Teacher, db: Db) -> CourseOut:
    course = Course(teacher_id=teacher.id, **body.model_dump())
    db.add(course)
    db.commit()
    return service.courses_out(db, Course.id == course.id)[0]


@router.put("/courses/{course_id}")
def update_course(course_id: uuid.UUID, body: CourseIn, teacher: Teacher, db: Db) -> CourseOut:
    course = own_course(db, teacher, course_id)
    for field, value in body.model_dump().items():
        setattr(course, field, value)
    db.commit()
    return service.courses_out(db, Course.id == course_id)[0]


@router.delete("/courses/{course_id}", status_code=204)
def delete_course(course_id: uuid.UUID, teacher: Teacher, db: Db, confirm: bool = False) -> None:
    course = own_course(db, teacher, course_id)
    # Supprimer le cours effacerait le signalement avant que l'administration l'ait lu.
    if course.blocked_note:
        raise BLOCKED
    pending = select(Report.id).where(Report.course_id == course_id, Report.status == "open")
    if db.scalar(pending.limit(1)):
        raise ApiError(409, "course_reported", "This course has a report awaiting a decision")
    enrolled = select(Enrollment.student_id).where(Enrollment.course_id == course_id)
    copies = select(Submission.student_id).join(Assessment).where(Assessment.course_id == course_id)
    live = (
        course.status == "published" or db.scalar(enrolled.limit(1)) or db.scalar(copies.limit(1))
    )
    if live and not confirm:
        raise ApiError(
            409, "confirmation_required", "Confirm the deletion: enrolments and copies are lost"
        )
    db.delete(course)
    db.commit()


@router.post("/courses/{course_id}/publish")
def publish(course_id: uuid.UUID, body: PublishIn, teacher: Teacher, db: Db) -> CourseOut:
    course = own_course(db, teacher, course_id)
    if body.published:
        if course.blocked_note:
            raise BLOCKED
        profile = db.get(TeacherProfile, teacher.id)
        if not profile or profile.status != "approved":
            raise ApiError(403, "profile_not_approved", "Your profile must be approved first")
        if not course.lessons:
            raise ApiError(409, "course_empty", "Add a lesson before publishing")
    course.status = "published" if body.published else "draft"
    db.commit()
    return service.courses_out(db, Course.id == course_id)[0]


@router.post("/courses/{course_id}/lessons", status_code=201)
def add_lesson(course_id: uuid.UUID, body: LessonIn, teacher: Teacher, db: Db) -> LessonTitle:
    own_course(db, teacher, course_id)
    last = db.scalar(select(func.max(Lesson.position)).where(Lesson.course_id == course_id))
    lesson = Lesson(course_id=course_id, position=(last or 0) + 1)
    fill(lesson, body)
    db.add(lesson)
    db.commit()
    return LessonTitle(id=lesson.id, title=lesson.title)


@router.get("/lessons/{lesson_id}")
def read_lesson(lesson_id: uuid.UUID, teacher: Teacher, db: Db) -> LessonEdit:
    lesson = own_lesson(db, teacher, lesson_id)
    questions = [
        QuestionIn(prompt=q.prompt, choices=q.choices, answer=q.answer, explanation=q.explanation)
        for q in lesson.questions
    ]
    return LessonEdit(
        attachments=[AttachmentOut.model_validate(item) for item in lesson.attachments],
        title=lesson.title,
        content=lesson.content,
        video_url=lesson.video_url,
        questions=questions,
    )


@router.put("/lessons/{lesson_id}")
def update_lesson(lesson_id: uuid.UUID, body: LessonIn, teacher: Teacher, db: Db) -> LessonTitle:
    lesson = own_lesson(db, teacher, lesson_id)
    fill(lesson, body)
    db.commit()
    return LessonTitle(id=lesson.id, title=lesson.title)


@router.delete("/lessons/{lesson_id}", status_code=204)
def delete_lesson(lesson_id: uuid.UUID, teacher: Teacher, db: Db) -> None:
    lesson = own_lesson(db, teacher, lesson_id)
    course = own_course(db, teacher, lesson.course_id)
    if course.status == "published" and len(course.lessons) == 1:
        raise ApiError(409, "course_published", "Unpublish the course first")
    db.delete(lesson)
    db.commit()


@router.get("/courses/{course_id}/students")
def students(course_id: uuid.UUID, teacher: Teacher, db: Db) -> list[Progress]:
    own_course(db, teacher, course_id)
    return service.progress(db, Course.id == course_id)
