import uuid
from typing import Annotated

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field, StringConstraints

from app.core.errors import ApiError
from app.modules.ai import orchestrator
from app.modules.assessments.schemas import ItemIn
from app.modules.courses.schemas import QuestionIn, Title
from app.modules.courses.teacher_router import Teacher, own_course
from app.modules.teachers.models import TeacherProfile
from app.modules.users.deps import Db

router = APIRouter(prefix="/teacher", tags=["assistant"])


class LessonText(BaseModel):
    title: Title
    content: Annotated[str, StringConstraints(min_length=20, max_length=20_000)]


class Draft(BaseModel):
    questions: list[QuestionIn]
    dropped: int = 0  # questions du modèle écartées car invérifiables dans la leçon


class HomeworkDraft(BaseModel):
    questions: list[ItemIn]
    dropped: int = 0


class OutlineAsk(BaseModel):
    description: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=20, max_length=2000)
    ]
    lessons: Annotated[int, Field(ge=1, le=5)] = 3


class OutlineDraft(BaseModel):
    lessons: list[orchestrator.OutlineLesson]
    dropped: int = 0


class Availability(BaseModel):
    enabled: bool
    ready: bool


@router.get("/ai")
def availability(request: Request, teacher: Teacher) -> Availability:
    url = request.app.state.settings.ai_url
    return Availability(enabled=bool(url), ready=orchestrator.is_ready(url))


@router.post("/courses/{course_id}/quiz-draft")
def quiz_draft(
    course_id: uuid.UUID, body: LessonText, request: Request, teacher: Teacher, db: Db
) -> Draft:
    """Propose des questions ; l'enseignant les relit puis enregistre lui-même la leçon."""
    course = own_course(db, teacher, course_id)
    profile = db.get(TeacherProfile, teacher.id)
    if not profile or profile.status != "approved":
        raise ApiError(403, "profile_not_approved", "Your profile must be approved first")
    language, level = course.language, course.level
    db.close()  # la génération dure des minutes : ne pas garder de connexion à la base
    settings = request.app.state.settings
    questions, dropped = orchestrator.quiz_draft(
        settings.ai_url, settings.ai_timeout_seconds, body.title, body.content, language, level
    )
    return Draft(questions=questions, dropped=dropped)


@router.post("/courses/{course_id}/homework-draft")
def homework_draft(
    course_id: uuid.UUID, request: Request, teacher: Teacher, db: Db
) -> HomeworkDraft:
    """Propose des questions de devoir tirées des leçons du cours ; rien n'est enregistré."""
    course = own_course(db, teacher, course_id)
    profile = db.get(TeacherProfile, teacher.id)
    if not profile or profile.status != "approved":
        raise ApiError(403, "profile_not_approved", "Your profile must be approved first")
    if not course.lessons:
        raise ApiError(409, "course_empty", "Add a lesson first")
    lessons = [(lesson.title, lesson.content) for lesson in course.lessons]
    title, language, level = course.title, course.language, course.level
    db.close()  # la génération dure des minutes : ne pas garder de connexion à la base
    settings = request.app.state.settings
    questions, dropped = orchestrator.homework_draft(
        settings.ai_url, settings.ai_timeout_seconds, title, lessons, language, level
    )
    return HomeworkDraft(questions=questions, dropped=dropped)


@router.post("/courses/{course_id}/outline-draft")
def outline_draft(
    course_id: uuid.UUID, body: OutlineAsk, request: Request, teacher: Teacher, db: Db
) -> OutlineDraft:
    """Propose des leçons à partir d'une description ; rien n'est enregistré."""
    course = own_course(db, teacher, course_id)
    profile = db.get(TeacherProfile, teacher.id)
    if not profile or profile.status != "approved":
        raise ApiError(403, "profile_not_approved", "Your profile must be approved first")
    title, language, level = course.title, course.language, course.level
    db.close()  # la génération dure des minutes : ne pas garder de connexion à la base
    settings = request.app.state.settings
    lessons, dropped = orchestrator.outline_draft(
        settings.ai_url,
        settings.ai_timeout_seconds,
        title,
        body.description,
        body.lessons,
        language,
        level,
    )
    return OutlineDraft(lessons=lessons, dropped=dropped)
