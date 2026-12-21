import uuid
from datetime import datetime, timedelta
from typing import Annotated, Literal

from pydantic import (
    AwareDatetime,
    BaseModel,
    Field,
    HttpUrl,
    StringConstraints,
    TypeAdapter,
    ValidationError,
    field_validator,
    model_validator,
)

MAX_LINK = 300


class SlotIn(BaseModel):
    starts_at: AwareDatetime
    ends_at: AwareDatetime
    capacity: Annotated[int, Field(ge=1, le=30)] = 1
    mode: Literal["online", "in_person"]

    @model_validator(mode="after")
    def plausible_duration(self) -> "SlotIn":
        if not timedelta(minutes=15) <= self.ends_at - self.starts_at <= timedelta(hours=4):
            raise ValueError("a lesson lasts between 15 minutes and 4 hours")
        return self


MAX_WEEKS = 26


class SlotSeriesIn(SlotIn):
    """Le même créneau chaque semaine, à la même heure, `weeks` fois (la première comprise)."""

    weeks: Annotated[int, Field(ge=2, le=MAX_WEEKS)]


class SlotEdit(BaseModel):
    """Horaire et places d'un créneau à venir (le mode ne change pas)."""

    starts_at: AwareDatetime
    ends_at: AwareDatetime
    capacity: Annotated[int, Field(ge=1, le=30)] = 1

    @model_validator(mode="after")
    def plausible_duration(self) -> "SlotEdit":
        if not timedelta(minutes=15) <= self.ends_at - self.starts_at <= timedelta(hours=4):
            raise ValueError("a lesson lasts between 15 minutes and 4 hours")
        return self


class SlotOut(BaseModel):
    id: uuid.UUID
    starts_at: datetime
    ends_at: datetime
    capacity: int
    remaining: int
    mode: str
    meeting_url: str | None = None  # seulement dans la liste de l'enseignant
    recording_url: str | None = None  # adresse de la vidéo reçue de l'enregistreur


class SeriesOut(BaseModel):
    created: list[SlotOut]
    skipped: list[datetime]  # semaines ignorées : un créneau existait déjà à cette heure


class MeetingIn(BaseModel):
    """Lien d'un autre outil de visio collé par l'enseignant : https, sans identifiants."""

    meeting_url: str | None = None

    @field_validator("meeting_url")
    @classmethod
    def https_link(cls, value: str | None) -> str | None:
        value = (value or "").strip()
        if not value:
            return None
        try:
            url = TypeAdapter(HttpUrl).validate_python(value)
        except ValidationError as error:
            raise ValueError("a link must be a valid address") from error
        if url.scheme != "https" or url.username or url.password or len(value) > MAX_LINK:
            raise ValueError("a link must be a short https address")
        return value


class BookingIn(BaseModel):
    slot_id: uuid.UUID
    student_id: uuid.UUID | None = None


class RescheduleIn(BaseModel):
    slot_id: uuid.UUID


class BookingOut(BaseModel):
    id: uuid.UUID
    slot_id: uuid.UUID
    status: str
    starts_at: datetime
    ends_at: datetime
    mode: str
    price_millimes: int
    teacher_id: uuid.UUID
    teacher_name: str
    student_id: uuid.UUID
    student_name: str
    reviewed: bool
    meeting_url: str | None = None
    recording_url: str | None = None


class LessonReviewIn(BaseModel):
    rating: Annotated[int, Field(ge=1, le=5)]
    comment: Annotated[str, StringConstraints(strip_whitespace=True, max_length=1000)] = ""
