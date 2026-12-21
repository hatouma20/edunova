"""Bibliothèque des cours de départ : l'enseignant copie ceux qu'il veut, en brouillon."""

import uuid
from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel
from sqlalchemy import select

from app.core.errors import ApiError
from app.modules.catalog.data import CODES, LEVELS
from app.modules.courses.models import Course
from app.modules.courses.teacher_router import NOT_FOUND, Teacher
from app.modules.users.deps import Db
from app.modules.users.models import User
from app.samples import SAMPLES, add_sample

router = APIRouter(prefix="/teacher/library", tags=["library"])
ORDER = {item["code"]: index for index, item in enumerate(LEVELS)}


class LibraryItem(BaseModel):
    title: str
    description: str
    subject: str
    level: str
    track: str | None
    language: str
    lessons: int
    course_id: uuid.UUID | None  # déjà dans les cours de cet enseignant


class AddIn(BaseModel):
    title: str


class Added(BaseModel):
    course_id: uuid.UUID


def offered() -> list[dict[str, Any]]:
    """Les cours de départ des niveaux et matières ouverts sur cette plateforme."""
    return [
        sample
        for sample in SAMPLES
        if sample["level"] in CODES["levels"] and sample["subject"] in CODES["subjects"]
    ]


def owned(db: Db, teacher: User) -> dict[str, uuid.UUID]:
    rows = db.execute(select(Course.title, Course.id).where(Course.teacher_id == teacher.id))
    return {title: course_id for title, course_id in rows}


@router.get("")
def library(teacher: Teacher, db: Db) -> list[LibraryItem]:
    mine = owned(db, teacher)
    ordered = sorted(offered(), key=lambda s: (ORDER[s["level"]], s["subject"], s["title"]))
    return [
        LibraryItem(
            title=sample["title"],
            description=sample["description"],
            subject=sample["subject"],
            level=sample["level"],
            track=sample.get("track"),
            language=sample["language"],
            lessons=len(sample["lessons"]),
            course_id=mine.get(sample["title"]),
        )
        for sample in ordered
    ]


@router.post("", status_code=201)
def add(body: AddIn, teacher: Teacher, db: Db) -> Added:
    sample = next((s for s in offered() if s["title"] == body.title), None)
    if sample is None:
        raise NOT_FOUND
    if body.title in owned(db, teacher):
        raise ApiError(409, "already_added", "This course is already in your courses")
    course = add_sample(db, teacher, sample)
    db.commit()
    return Added(course_id=course.id)
