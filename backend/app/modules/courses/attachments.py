"""Fichiers joints aux leçons (PDF ou Word .docx) : envoi par l'auteur, lecture par le lecteur."""

import io
import uuid
import zipfile
from typing import Annotated
from urllib.parse import quote

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy import func, select

from app.core.errors import ApiError
from app.core.pdf import pdf_response
from app.modules.courses.models import Attachment, Course, Lesson
from app.modules.courses.router import readable_lesson
from app.modules.courses.schemas import AttachmentOut
from app.modules.courses.teacher_router import NOT_FOUND, Teacher, own_lesson
from app.modules.teachers.models import TeacherProfile
from app.modules.users.deps import CurrentUser, Db
from app.modules.users.models import User

DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
MAX_SIZE = 5 * 1024 * 1024
MAX_UNPACKED = 60 * 1024 * 1024
MAX_PER_LESSON = 3
TEACHER_QUOTA = 100 * 1024 * 1024

router = APIRouter(tags=["courses"])


def safe_filename(name: str, extension: str = "pdf") -> str:
    """Garde le nom lisible, sans chemin ni caractère invisible, avec l'extension du vrai format."""
    name = name.replace("\\", "/").rsplit("/", 1)[-1]
    name = "".join(character for character in name if character.isprintable()).strip(" .")
    suffix = f".{extension}"
    stem = name[: -len(suffix)] if name.lower().endswith(suffix) else name
    return (stem.strip(" .")[:150] or "document") + suffix


def is_plain_docx(data: bytes) -> bool:
    """Un .docx sans macro : une archive qui contient le texte Word et aucun code."""
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            names = [item.filename.lower() for item in archive.infolist()]
            unpacked = sum(item.file_size for item in archive.infolist())
    except zipfile.BadZipFile:
        return False
    return (
        "word/document.xml" in names
        and unpacked <= MAX_UNPACKED
        and not any("vbaproject" in name or name.endswith(".bin") for name in names)
    )


def kind_of(data: bytes) -> str | None:
    if data.startswith(b"%PDF-"):
        return "pdf"
    if data.startswith(b"PK\x03\x04") and is_plain_docx(data):
        return "docx"
    return None


async def file_body(request: Request) -> bytes:
    """Lit le corps brut et s'arrête dès que la taille maximale est dépassée."""
    content_type = request.headers.get("content-type", "").split(";")[0].strip()
    if content_type not in ("application/pdf", DOCX):
        raise ApiError(415, "not_a_pdf", "Only PDF and Word (.docx) files are accepted")
    data = bytearray()
    async for chunk in request.stream():
        data += chunk
        if len(data) > MAX_SIZE:
            raise ApiError(413, "file_too_large", "The file is too large")
    kind = kind_of(bytes(data))
    if kind is None or (kind == "pdf") != (content_type == "application/pdf"):
        raise ApiError(415, "not_a_pdf", "Only PDF and Word (.docx) files are accepted")
    return bytes(data)


@router.post("/teacher/lessons/{lesson_id}/attachments", status_code=201)
def add_attachment(
    lesson_id: uuid.UUID,
    filename: str,
    teacher: Teacher,  # avant le corps : un inconnu ne doit rien pouvoir envoyer
    data: Annotated[bytes, Depends(file_body)],
    db: Db,
) -> AttachmentOut:
    own_lesson(db, teacher, lesson_id)
    profile = db.get(TeacherProfile, teacher.id)
    if not profile or profile.status != "approved":
        raise ApiError(403, "profile_not_approved", "Your profile must be approved first")
    # Verrou sur l'enseignant : deux envois simultanés ne contournent pas les limites.
    db.execute(select(User.id).where(User.id == teacher.id).with_for_update())
    count = db.scalar(select(func.count()).where(Attachment.lesson_id == lesson_id))
    if (count or 0) >= MAX_PER_LESSON:
        raise ApiError(409, "too_many_files", "This lesson already has the maximum of files")
    used = db.scalar(
        select(func.coalesce(func.sum(Attachment.size), 0))
        .join(Lesson, Lesson.id == Attachment.lesson_id)
        .join(Course, Course.id == Lesson.course_id)
        .where(Course.teacher_id == teacher.id)
    )
    if (used or 0) + len(data) > TEACHER_QUOTA:
        raise ApiError(409, "quota_exceeded", "Your storage space is full")
    attachment = Attachment(
        lesson_id=lesson_id,
        filename=safe_filename(filename, kind_of(data) or "pdf"),
        size=len(data),
        data=data,
    )
    db.add(attachment)
    db.commit()
    return AttachmentOut.model_validate(attachment)


@router.delete("/teacher/attachments/{attachment_id}", status_code=204)
def delete_attachment(attachment_id: uuid.UUID, teacher: Teacher, db: Db) -> None:
    attachment = db.get(Attachment, attachment_id)
    if attachment is None:
        raise NOT_FOUND
    own_lesson(db, teacher, attachment.lesson_id)
    db.delete(attachment)
    db.commit()


@router.get("/attachments/{attachment_id}", response_class=Response)
def download(attachment_id: uuid.UUID, user: CurrentUser, db: Db, view: bool = False) -> Response:
    attachment = db.get(Attachment, attachment_id)
    if attachment is None:
        raise NOT_FOUND
    readable_lesson(db, user, attachment.lesson_id)
    if attachment.filename.endswith(".docx"):  # un document Word se télécharge, il ne s'affiche pas
        return Response(
            attachment.data,
            media_type=DOCX,
            headers={
                "Content-Disposition": (
                    f"attachment; filename*=UTF-8''{quote(attachment.filename, safe='')}"
                ),
                "Cache-Control": "private, no-store",
                "X-Content-Type-Options": "nosniff",
            },
        )
    return pdf_response(attachment.data, attachment.filename, view=view)
