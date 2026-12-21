"""Images des leçons et des énoncés : créées par un import, lues par qui peut lire le cours."""

import re
import uuid
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Response
from sqlalchemy import and_, delete, func, select

from app.core.errors import ApiError
from app.modules.assessments.models import Assessment
from app.modules.assessments.router import reachable
from app.modules.courses.importer import Picture
from app.modules.courses.models import Lesson, LessonImage
from app.modules.courses.router import readable_course
from app.modules.users.deps import CurrentUser, Db

COURSE_QUOTA = 40 * 1024 * 1024
ORPHAN_AGE = timedelta(hours=1)
REFERENCE = re.compile(r"img:([0-9a-fA-F-]{36})")

router = APIRouter(tags=["courses"])


def tidy(
    db: Db, course_id: uuid.UUID | None = None, *, teacher_id: uuid.UUID | None = None
) -> None:
    """Supprime les images d'imports abandonnés (hors leçons et devoirs, vieilles d'une heure).

    Soit celles d'un cours, soit (`teacher_id`) celles des séries d'un enseignant sans cours.
    """
    cutoff = datetime.now(UTC) - ORPHAN_AGE
    mine = (
        LessonImage.course_id == course_id
        if course_id
        else and_(LessonImage.teacher_id == teacher_id, LessonImage.course_id.is_(None))
    )
    old = db.scalars(select(LessonImage.id).where(mine, LessonImage.created_at < cutoff)).all()
    if not old:
        return
    if course_id:
        texts = list(db.scalars(select(Lesson.content).where(Lesson.course_id == course_id)))
        kept = Assessment.course_id == course_id
    else:
        texts = []
        kept = and_(Assessment.teacher_id == teacher_id, Assessment.course_id.is_(None))
    # Les devoirs et examens peuvent citer les images de leur cours (import d'un énoncé).
    used = {match.lower() for text in texts for match in REFERENCE.findall(text)}
    for assessment in db.scalars(select(Assessment).where(kept)):
        used |= cited(assessment)
    unused = [image for image in old if str(image) not in used]
    if unused:
        db.execute(delete(LessonImage).where(LessonImage.id.in_(unused)))
        db.commit()


def store(
    db: Db,
    course_id: uuid.UUID | None,
    pictures: dict[int, Picture],
    *,
    teacher_id: uuid.UUID | None = None,
) -> dict[int, uuid.UUID]:
    """Enregistre les images citées ; l'espace du cours (ou de l'enseignant) est borné."""
    mine = (
        LessonImage.course_id == course_id
        if course_id
        else and_(LessonImage.teacher_id == teacher_id, LessonImage.course_id.is_(None))
    )
    used = db.scalar(select(func.coalesce(func.sum(LessonImage.size), 0)).where(mine))
    if (used or 0) + sum(len(p.data) for p in pictures.values()) > COURSE_QUOTA:
        raise ApiError(409, "quota_exceeded", "This course has reached its image space")
    stored: dict[int, uuid.UUID] = {}
    for index, picture in pictures.items():
        image = LessonImage(
            course_id=course_id,
            teacher_id=None if course_id else teacher_id,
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
    return picture(image)


def picture(image: LessonImage) -> Response:
    return Response(
        image.data,
        media_type=image.content_type,
        headers={
            "Cache-Control": "private, max-age=3600",
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "default-src 'none'; sandbox",
        },
    )


def cited(assessment: Assessment) -> set[str]:
    texts = [assessment.instructions]
    for question in assessment.questions:
        texts += [str(question.get("prompt", "")), str(question.get("explanation", ""))]
    return {match.lower() for text in texts for match in REFERENCE.findall(text)}


@router.get("/assessments/{assessment_id}/images/{image_id}", response_class=Response)
def read_assessment_image(
    assessment_id: uuid.UUID, image_id: uuid.UUID, user: CurrentUser, db: Db
) -> Response:
    """Image d'une série sans cours : lue par un élève à qui elle s'adresse, si elle y est citée."""
    assessment = reachable(db, user, assessment_id)
    image = db.get(LessonImage, image_id)
    if (
        image is None
        or image.course_id is not None
        or image.teacher_id != assessment.teacher_id
        or str(image.id) not in cited(assessment)
    ):
        raise ApiError(404, "not_found", "Not found")
    return picture(image)
