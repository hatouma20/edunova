import uuid
from typing import Annotated

from fastapi import APIRouter, Request
from pydantic import BaseModel, StringConstraints

from app.core.errors import ApiError
from app.modules.ai import orchestrator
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


class Availability(BaseModel):
    enabled: bool


@router.get("/ai")
def availability(request: Request, teacher: Teacher) -> Availability:
    return Availability(enabled=bool(request.app.state.settings.ai_url))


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
    return Draft(
        questions=orchestrator.quiz_draft(
            settings.ai_url,
            settings.ai_timeout_seconds,
            body.title,
            body.content,
            language,
            level,
        )
    )
