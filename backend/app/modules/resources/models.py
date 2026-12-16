import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    LargeBinary,
    String,
    false,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class Resource(Base):
    """Document, livre (PDF gardés en base, comme les pièces jointes) ou lien vers une vidéo."""

    __tablename__ = "resources"
    __table_args__ = (
        CheckConstraint("kind IN ('document','book','video')", "kind"),
        CheckConstraint(
            "(kind = 'video' AND url IS NOT NULL AND data IS NULL)"
            " OR (kind <> 'video' AND data IS NOT NULL AND url IS NULL)",
            "content",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    kind: Mapped[str] = mapped_column(String(10))
    title: Mapped[str] = mapped_column(String(160))
    description: Mapped[str | None] = mapped_column(String(500))
    subject: Mapped[str] = mapped_column(String(32))
    level: Mapped[str] = mapped_column(String(16), index=True)
    url: Mapped[str | None] = mapped_column(String(500))
    filename: Mapped[str | None] = mapped_column(String(160))
    size: Mapped[int | None]
    data: Mapped[bytes | None] = mapped_column(LargeBinary, deferred=True)
    author_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    # Masqué par l'administration : invisible pour les élèves, conservé pour l'auteur.
    cover: Mapped[bytes | None] = mapped_column(LargeBinary, deferred=True)
    cover_done: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    hidden: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
