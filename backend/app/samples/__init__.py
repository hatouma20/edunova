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
    PRIMARY
    + COLLEGE
    + SECONDARY
    + LANGUAGES
    + SCIENCES
    + read("primary.json")
    + read("upper.json")
    + read("options.json")
    + read("program_college.json")
    + read("program_lycee_a.json")
    + read("program_lycee_b.json")
    + read("program_filieres.json")
    + read("program_core2.json")
    + read("program_core3.json")
    + read("program_pilot.json")
)
HOMEWORK_DELAY = timedelta(days=30)  # date provisoire, à ajuster avant publication


def add_sample(db: Session, teacher: User, sample: dict[str, Any]) -> Course:
    """Copie un cours de départ et son devoir chez cet enseignant, sans valider la transaction."""
    fields = {k: v for k, v in sample.items() if k not in ("lessons", "homework", "exam")}
    course = Course(teacher_id=teacher.id, status="draft", **fields)
    course.lessons = [
        Lesson(
            position=index,
            title=lesson["title"],
            content=lesson["content"],
            questions=[Question(position=i, **item) for i, item in enumerate(lesson["questions"])],
        )
        for index, lesson in enumerate(sample["lessons"], start=1)
    ]
    db.add(course)
    db.flush()
    db.add(
        Assessment(
            course_id=course.id,
            teacher_id=teacher.id,
            kind="homework",
            status="draft",
            due_at=datetime.now(UTC) + HOMEWORK_DELAY,
            **sample["homework"],
        )
    )
    if "exam" in sample:
        db.add(
            Assessment(
                course_id=course.id,
                teacher_id=teacher.id,
                kind="exam",
                status="draft",
                due_at=datetime.now(UTC) + HOMEWORK_DELAY,
                **sample["exam"],
            )
        )
    return course


def load_samples(db: Session, teacher: User) -> int:
    """Ajoute à cet enseignant les cours qu'il n'a pas encore. Renvoie le nombre créé."""
    existing = set(db.scalars(select(Course.title).where(Course.teacher_id == teacher.id)))
    missing = [sample for sample in SAMPLES if sample["title"] not in existing]
    for sample in missing:
        add_sample(db, teacher, sample)
    db.commit()
    return len(missing)
