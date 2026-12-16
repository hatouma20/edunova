"""Importer un PDF ou un document Word : propose des leçons, l'enseignant relit et enregistre."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel

from app.core.errors import ApiError
from app.modules.courses import importer
from app.modules.courses.schemas import Title
from app.modules.courses.teacher_router import Teacher, own_course
from app.modules.users.deps import Db

router = APIRouter(prefix="/teacher", tags=["courses"])


class DraftLesson(BaseModel):
    title: Title
    content: str


class ImportDraft(BaseModel):
    lessons: list[DraftLesson]
    truncated: bool = False


async def document_body(request: Request) -> bytes:
    """Lit le corps brut et s'arrête dès que la taille maximale est dépassée."""
    data = bytearray()
    async for chunk in request.stream():
        data += chunk
        if len(data) > importer.MAX_SIZE:
            raise ApiError(413, "file_too_large", "The file is too large")
    return bytes(data)


@router.post("/courses/{course_id}/import")
def import_document(
    course_id: uuid.UUID,
    teacher: Teacher,  # avant le corps : un inconnu ne doit rien pouvoir envoyer
    data: Annotated[bytes, Depends(document_body)],
    db: Db,
) -> ImportDraft:
    course = own_course(db, teacher, course_id)
    language = course.language
    db.close()  # la lecture peut durer : ne pas garder de connexion à la base
    blocks = importer.read(data)
    lessons, truncated = importer.to_lessons(blocks, language) if blocks else ([], False)
    if not lessons:
        raise ApiError(422, "import_empty", "No readable text was found in this document")
    return ImportDraft(
        lessons=[DraftLesson(title=title, content=content) for title, content in lessons],
        truncated=truncated,
    )
