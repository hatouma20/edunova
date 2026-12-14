import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, LargeBinary, String, Text, func
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class TeacherProfile(Base):
    __tablename__ = "teacher_profiles"
    __table_args__ = (
        CheckConstraint("status IN ('pending','approved','rejected')", "status"),
        CheckConstraint("price_millimes >= 0", "price"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    headline: Mapped[str] = mapped_column(String(120))
    bio: Mapped[str] = mapped_column(Text)
    diplomas: Mapped[str] = mapped_column(Text)
    experience_years: Mapped[int]
    subjects: Mapped[list[str]] = mapped_column(ARRAY(String(32)))
    levels: Mapped[list[str]] = mapped_column(ARRAY(String(8)))
    languages: Mapped[list[str]] = mapped_column(ARRAY(String(2)))
    price_millimes: Mapped[int]  # 1 dinar tunisien = 1000 millimes
    mode: Mapped[str] = mapped_column(String(10))
    governorate: Mapped[str | None] = mapped_column(String(32))
    video_url: Mapped[str | None] = mapped_column(String(300))
    status: Mapped[str] = mapped_column(String(10), index=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class TeacherPhoto(Base):
    """À part du profil : les octets ne sont lus que pour servir l'image."""

    __tablename__ = "teacher_photos"

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    data: Mapped[bytes] = mapped_column(LargeBinary)
    version: Mapped[str] = mapped_column(String(12))  # change d'adresse à chaque envoi
