import uuid
from datetime import datetime
from typing import Annotated, Literal

from pydantic import AwareDatetime, BaseModel, Field, StringConstraints

Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]


class SessionIn(BaseModel):
    title: Title
    starts_at: AwareDatetime
    duration_minutes: Annotated[int, Field(ge=10, le=240)] = 60


class ResponseIn(BaseModel):
    answer: Literal["yes", "no"]


class ResponseOut(BaseModel):
    name: str
    answer: str


class SessionOut(BaseModel):
    id: uuid.UUID
    course_id: uuid.UUID
    title: str
    starts_at: datetime
    ends_at: datetime
    # Le lien n'est montré aux élèves qu'à l'approche de la séance, jusqu'à sa fin.
    meeting_url: str | None
    has_recording: bool
    answer: str | None = None  # ma réponse à l'invitation
    responses: list[ResponseOut] = []  # seulement pour l'enseignant
