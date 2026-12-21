import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class Assessment(Base):
    """Devoir ou examen. Les questions sont figées à la publication, d'où le JSONB."""

    __tablename__ = "assessments"
    __table_args__ = (
        CheckConstraint("kind IN ('homework','exam')", "kind"),
        CheckConstraint("status IN ('draft','published')", "status"),
        CheckConstraint("kind <> 'exam' OR duration_minutes IS NOT NULL", "duration"),
        # Rattaché à un cours, ou série indépendante qui dit à qui elle s'adresse.
        CheckConstraint(
            "course_id IS NOT NULL OR (level IS NOT NULL AND subject IS NOT NULL)", "audience"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    course_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("courses.id", ondelete="CASCADE"), index=True
    )
    teacher_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    # Série indépendante d'un cours : matière, niveau et section visés.
    subject: Mapped[str | None] = mapped_column(String(32))
    level: Mapped[str | None] = mapped_column(String(8))
    track: Mapped[str | None] = mapped_column(String(16))
    kind: Mapped[str] = mapped_column(String(10))
    title: Mapped[str] = mapped_column(String(160))
    instructions: Mapped[str] = mapped_column(Text)
    due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    duration_minutes: Mapped[int | None]
    status: Mapped[str] = mapped_column(String(10), default="draft")
    questions: Mapped[list[dict[str, Any]]] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Submission(Base):
    """Une seule copie par élève et par évaluation."""

    __tablename__ = "submissions"

    assessment_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("assessments.id", ondelete="CASCADE"), primary_key=True
    )
    student_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    answers: Mapped[list[int | str | None]] = mapped_column(JSONB)
    # Points obtenus par question ; None tant que l'enseignant n'a pas corrigé.
    awarded: Mapped[list[int | None] | None] = mapped_column(JSONB)
    feedback: Mapped[str] = mapped_column(Text, default="")
