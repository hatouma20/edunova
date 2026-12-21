"""Importer un PDF ou un document Word : propose des leçons, l'enseignant relit et enregistre."""

import re
import uuid
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel

from app.core.errors import ApiError
from app.modules.courses import images, importer, pdf_faithful
from app.modules.courses.models import LessonImage
from app.modules.courses.schemas import Title
from app.modules.courses.teacher_router import Teacher, own_course
from app.modules.users.deps import Db

router = APIRouter(prefix="/teacher", tags=["courses"])
IMAGE = re.compile(r"!\[([^\]]*)\]\(img:(\d+)\)")


class DraftLesson(BaseModel):
    title: Title
    content: str


class ImportDraft(BaseModel):
    lessons: list[DraftLesson]
    truncated: bool = False


def course_title(name: str) -> str:
    """Le nom du fichier, sans dossier ni extension, devient le titre de la leçon."""
    stem = re.sub(r"\.[A-Za-z0-9]{1,5}$", "", name.replace("\\", "/").rsplit("/", 1)[-1])
    title = " ".join("".join(c for c in stem if c.isprintable()).split())[:140]
    return title if len(title) >= 3 else "Cours"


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
    mode: Literal["text", "pages", "faithful"] = "text",
    name: str = "",
    target: Literal["lesson", "question"] = "lesson",
) -> ImportDraft:
    course = own_course(db, teacher, course_id)
    return read_document(db, data, course.language, mode, name, target, course_id=course_id)


@router.post("/import")
def import_standalone(
    teacher: Teacher,
    data: Annotated[bytes, Depends(document_body)],
    db: Db,
    mode: Literal["text", "pages", "faithful"] = "faithful",
    name: str = "",
    language: Literal["ar", "fr", "en"] = "fr",
) -> ImportDraft:
    """Énoncé d'une série sans cours : ses images restent à l'enseignant."""
    return read_document(db, data, language, mode, name, "question", teacher_id=teacher.id)


@router.get("/images/{image_id}", response_class=Response)
def own_image(image_id: uuid.UUID, teacher: Teacher, db: Db) -> Response:
    image = db.get(LessonImage, image_id)
    if image is None or image.course_id is not None or image.teacher_id != teacher.id:
        raise ApiError(404, "not_found", "Not found")
    return images.picture(image)


def read_document(
    db: Db,
    data: bytes,
    language: str,
    mode: str,
    name: str,
    target: str,
    *,
    course_id: uuid.UUID | None = None,
    teacher_id: uuid.UUID | None = None,
) -> ImportDraft:
    db.close()  # la lecture peut durer : ne pas garder de connexion à la base
    # Un énoncé d'examen se lit comme du texte : chaque partie doit tenir dans une question.
    questions = target == "question"
    if mode == "pages" and not questions and data.startswith(b"%PDF-"):
        # Mise en page exacte : une image par page, sans lire le texte.
        document, truncated = importer.pdf_pages(data)
        lessons = importer.page_lessons(document.blocks, course_title(name))
    else:
        limit = importer.QUESTION_LIMIT if questions else importer.LESSON_LIMIT
        if mode == "faithful" and data.startswith(b"%PDF-"):
            # Texte sûr en texte, formules et figures en image exacte (voir pdf_faithful.py).
            document, cut = pdf_faithful.pdf_faithful(data)
        else:
            document, cut = importer.read(data), False
        blocks = document.blocks
        lessons, truncated = (
            importer.to_lessons(blocks, language, limit, course_title(name) if name else "")
            if blocks
            else ([], False)
        )
        truncated = truncated or cut
    if not lessons:
        raise ApiError(422, "import_empty", "No readable text was found in this document")
    # Seules les images des leçons gardées sont enregistrées.
    cited = {
        int(found.group(2)) for _, content in lessons for found in IMAGE.finditer(content)
    } & set(range(len(document.pictures)))
    images.tidy(db, course_id, teacher_id=teacher_id)
    stored = images.store(
        db, course_id, {n: document.pictures[n] for n in sorted(cited)}, teacher_id=teacher_id
    )

    def relink(content: str) -> str:
        """`img:N` devient `img:<identifiant>` ; une image non gardée disparaît du texte."""

        def swap(found: re.Match[str]) -> str:
            n = int(found.group(2))
            return f"![{found.group(1)}](img:{stored[n]})" if n in stored else ""

        return IMAGE.sub(swap, content).strip()

    return ImportDraft(
        lessons=[DraftLesson(title=title, content=relink(content)) for title, content in lessons],
        truncated=truncated,
    )
