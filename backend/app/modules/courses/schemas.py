import uuid
from datetime import datetime
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    HttpUrl,
    StringConstraints,
    model_validator,
)

from app.modules.catalog.data import LEVEL_TRACKS
from app.modules.teachers.router import known

Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=160)]
Choice = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]
Note = Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)]


class CourseIn(BaseModel):
    title: Title
    description: Note
    subject: Annotated[str, known("subjects")]
    level: Annotated[str, known("levels")]
    track: Annotated[str, known("tracks")] | None = None
    language: Literal["ar", "fr", "en"]

    @model_validator(mode="after")
    def track_belongs_to_level(self) -> "CourseIn":
        if self.track is not None and self.track not in LEVEL_TRACKS.get(self.level, []):
            raise ValueError("this track does not exist at this level")
        return self


class QuestionIn(BaseModel):
    prompt: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)]
    choices: Annotated[list[Choice], Field(min_length=2, max_length=6)]
    answer: Annotated[int, Field(ge=0)]
    explanation: Note = ""

    @model_validator(mode="after")
    def answer_is_a_choice(self) -> "QuestionIn":
        if self.answer >= len(self.choices):
            raise ValueError("answer must point to one of the choices")
        return self


class LessonIn(BaseModel):
    title: Title
    content: Annotated[str, StringConstraints(min_length=1, max_length=20_000)]
    video_url: HttpUrl | None = None
    questions: Annotated[list[QuestionIn], Field(max_length=30)] = []


class AttachmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    filename: str
    size: int


class LessonEdit(LessonIn):
    attachments: list[AttachmentOut]


class CertificateOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    student_name: str
    course_title: str
    teacher_name: str
    issued_at: datetime


class PublishIn(BaseModel):
    published: bool


class EnrollIn(BaseModel):
    student_id: uuid.UUID | None = None


class SubmitIn(BaseModel):
    answers: Annotated[list[int], Field(max_length=30)]


class LessonTitle(BaseModel):
    id: uuid.UUID
    title: str


class CourseOut(BaseModel):
    id: uuid.UUID
    title: str
    description: str
    subject: str
    level: str
    track: str | None = None
    language: str
    status: str
    teacher_name: str
    lessons: list[LessonTitle]
    blocked_note: str | None = None


class PublicQuestion(BaseModel):
    prompt: str
    choices: list[str]


class LessonOut(BaseModel):
    id: uuid.UUID
    course_id: uuid.UUID
    title: str
    content: str
    video_url: str | None
    questions: list[PublicQuestion]
    attachments: list[AttachmentOut]


class Correction(BaseModel):
    correct: bool
    answer: int
    explanation: str


class ResultOut(BaseModel):
    score: int
    total: int
    corrections: list[Correction]


class Progress(BaseModel):
    course_id: uuid.UUID
    title: str
    subject: str
    student_id: uuid.UUID
    student_name: str
    lessons: int
    completed: int
    average: int | None
