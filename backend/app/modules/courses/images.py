"""Images des leçons et des énoncés : créées par un import, lues par qui peut lire le cours."""

import re
import uuid
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Response
from sqlalchemy import delete, func, select

from app.core.errors import ApiError
from app.modules.assessments.models import Assessment
from app.modules.courses.importer import Picture
from app.modules.courses.models import Lesson, LessonImage
from app.modules.courses.router import readable_course
from app.modules.users.deps import CurrentUser, Db

COURSE_QUOTA = 40 * 1024 * 1024
ORPHAN_AGE = timedelta(hours=1)
REFERENCE = re.compile(r"img:([0-9a-fA-F-]{36})")

router = APIRouter(tags=["courses"])


def tidy(db: Db, course_id: uuid.UUID) -> None:
    """Supprime les images d'imports abandonnés (hors leçons et devoirs, vieilles d'une heure)."""
    cutoff = datetime.now(UTC) - ORPHAN_AGE
    old = db.scalars(
        select(LessonImage.id).where(
            LessonImage.course_id == course_id, LessonImage.created_at < cutoff
        )
    ).all()
    if not old:
        return
    texts = list(db.scalars(select(Lesson.content).where(Lesson.course_id == course_id)))
    # Les devoirs et examens peuvent citer les images de leur cours (import d'un énoncé).
    for assessment in db.scalars(select(Assessment).where(Assessment.course_id == course_id)):
        texts.append(assessment.instructions)
        for question in assessment.questions:
            texts += [str(question.get("prompt", "")), str(question.get("explanation", ""))]
    used = {match.lower() for text in texts for match in REFERENCE.findall(text)}
    unused = [image for image in old if str(image) not in used]
    if unused:
        db.execute(delete(LessonImage).where(LessonImage.id.in_(unused)))
        db.commit()


def store(db: Db, course_id: uuid.UUID, pictures: dict[int, Picture]) -> dict[int, uuid.UUID]:
    """Enregistre les images citées ; l'espace du cours est borné."""
    used = db.scalar(
        select(func.coalesce(func.sum(LessonImage.size), 0)).where(
            LessonImage.course_id == course_id
        )
    )
    if (used or 0) + sum(len(p.data) for p in pictures.values()) > COURSE_QUOTA:
        raise ApiError(409, "quota_exceeded", "This course has reached its image space")
    stored: dict[int, uuid.UUID] = {}
    for index, picture in pictures.items():
        image = LessonImage(
            course_id=course_id,
            content_type=picture.content_type,
            size=len(picture.data),
            data=picture.data,
        )
        db.add(image)
        db.flush()
        stored[index] = image.id
    db.commit()
    return stored


@router.get("/courses/{course_id}/images/{image_id}", response_class=Response)
def read_image(course_id: uuid.UUID, image_id: uuid.UUID, user: CurrentUser, db: Db) -> Response:
    readable_course(db, user, course_id)
    image = db.get(LessonImage, image_id)
    if image is None or image.course_id != course_id:
        raise ApiError(404, "not_found", "Not found")
    return Response(
        image.data,
        media_type=image.content_type,
        headers={
            "Cache-Control": "private, max-age=3600",
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "default-src 'none'; sandbox",
        },
    )
