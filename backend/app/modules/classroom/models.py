import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class ClassSession(Base):
    """Séance de visio d'un cours : lien envoyé aux élèves inscrits, puis enregistrement."""

    __tablename__ = "class_sessions"
    __table_args__ = (CheckConstraint("ends_at > starts_at", "order"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    course_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("courses.id", ondelete="CASCADE"), index=True
    )
    title: Mapped[str] = mapped_column(String(120))
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    # Nom de la salle (minuscules, comme Jitsi) : l'enregistreur retrouve la séance par lui.
    room: Mapped[str] = mapped_column(String(60), unique=True)
    meeting_url: Mapped[str] = mapped_column(String(300))
    # Fichier vidéo reçu de l'enregistreur, relatif au dossier des enregistrements.
    recording_file: Mapped[str | None] = mapped_column(String(200))
    recording_size: Mapped[int | None]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class SessionResponse(Base):
    """La réponse d'un élève (ou de son parent) à l'invitation : je participe ou non."""

    __tablename__ = "session_responses"
    __table_args__ = (CheckConstraint("answer IN ('yes','no')", "answer"),)

    session_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("class_sessions.id", ondelete="CASCADE"), primary_key=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    answer: Mapped[str] = mapped_column(String(3))
    answered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
