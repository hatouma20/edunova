"""Cours de départ, originaux. Créés en BROUILLON : un enseignant les relit avant publication."""

from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.assessments.models import Assessment
from app.modules.courses.models import Course, Lesson, Question
from app.modules.users.models import User
from app.samples.college import COLLEGE
from app.samples.from_json import read
from app.samples.languages import LANGUAGES
from app.samples.primary import PRIMARY
from app.samples.sciences import SCIENCES
from app.samples.secondary import SECONDARY

SAMPLES: list[dict[str, Any]] = (
    PRIMARY + COLLEGE + SECONDARY + LANGUAGES + SCIENCES + read("primary.json") + read("upper.json")
)
HOMEWORK_DELAY = timedelta(days=30)  # date provisoire, à ajuster avant publication


def load_samples(db: Session, teacher: User) -> int:
    """Ajoute à cet enseignant les cours qu'il n'a pas encore. Renvoie le nombre créé."""
    existing = set(db.scalars(select(Course.title).where(Course.teacher_id == teacher.id)))
    created = 0
    for sample in SAMPLES:
        if sample["title"] in existing:
            continue
        fields = {k: v for k, v in sample.items() if k not in ("lessons", "homework")}
        course = Course(teacher_id=teacher.id, status="draft", **fields)
        course.lessons = [
            Lesson(
                position=index,
                title=lesson["title"],
                content=lesson["content"],
                questions=[
                    Question(position=i, **item) for i, item in enumerate(lesson["questions"])
                ],
            )
            for index, lesson in enumerate(sample["lessons"], start=1)
        ]
        db.add(course)
        db.flush()
        db.add(
            Assessment(
                course_id=course.id,
                kind="homework",
                status="draft",
                due_at=datetime.now(UTC) + HOMEWORK_DELAY,
                **sample["homework"],
            )
        )
        created += 1
    db.commit()
    return created
