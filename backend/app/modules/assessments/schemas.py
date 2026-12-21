import uuid
from datetime import datetime
from typing import Annotated, Literal

from pydantic import (
    AwareDatetime,
    BaseModel,
    Field,
    StrictInt,
    StrictStr,
    StringConstraints,
    model_validator,
)

from app.modules.catalog.data import LEVEL_TRACKS
from app.modules.courses.schemas import Choice, Note, Title
from app.modules.teachers.router import known

Kind = Literal["homework", "exam"]
Status = Literal["todo", "in_progress", "submitted", "graded", "missed"]


class ItemIn(BaseModel):
    type: Literal["choice", "text"]
    prompt: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]
    choices: Annotated[list[Choice], Field(max_length=6)] = []
    answer: Annotated[int, Field(ge=0)] | None = None
    explanation: Note = ""  # corrigé ou barème
    points: Annotated[int, Field(ge=1, le=100)]

    @model_validator(mode="after")
    def coherent(self) -> "ItemIn":
        if self.type == "choice":
            if len(self.choices) < 2 or self.answer is None or self.answer >= len(self.choices):
                raise ValueError("a choice question needs choices and a right answer")
        else:
            self.choices, self.answer = [], None
        return self


class AssessmentIn(BaseModel):
    kind: Kind
    title: Title
    instructions: Note = ""
    due_at: AwareDatetime
    duration_minutes: Annotated[int, Field(ge=5, le=240)] | None = None
    questions: Annotated[list[ItemIn], Field(min_length=1, max_length=40)]

    @model_validator(mode="after")
    def exams_are_timed(self) -> "AssessmentIn":
        if self.kind == "exam" and self.duration_minutes is None:
            raise ValueError("an exam needs a duration")
        if self.kind == "homework":
            self.duration_minutes = None
        return self


class StandaloneIn(AssessmentIn):
    """Série d'exercices ou examen écrit sans cours : on dit à qui il s'adresse."""

    subject: Annotated[str, known("subjects")]
    level: Annotated[str, known("levels")]
    track: Annotated[str, known("tracks")] | None = None

    @model_validator(mode="after")
    def track_belongs_to_level(self) -> "StandaloneIn":
        if self.track is not None and self.track not in LEVEL_TRACKS.get(self.level, []):
            raise ValueError("this track does not exist at this level")
        return self


class AssessmentOut(AssessmentIn):
    id: uuid.UUID
    course_id: uuid.UUID | None  # vide pour une série indépendante d'un cours
    subject: str | None = None
    level: str | None = None
    track: str | None = None
    status: str


class TeacherListItem(BaseModel):
    """Une ligne de la page « Devoirs et examens » de l'enseignant."""

    id: uuid.UUID
    course_id: uuid.UUID | None
    course_title: str
    subject: str
    level: str
    track: str | None
    kind: Kind
    title: str
    status: str
    due_at: datetime
    duration_minutes: int | None
    questions: int
    points: int
    copies: int
    to_grade: int


class Summary(BaseModel):
    id: uuid.UUID
    kind: Kind
    title: str
    course_title: str
    subject: str
    level: str
    track: str | None
    due_at: datetime
    duration_minutes: int | None
    student_id: uuid.UUID
    student_name: str
    status: Status
    mark: float | None  # sur 20


class PublicItem(BaseModel):
    type: str
    prompt: str
    choices: list[str]
    points: int


class CorrectionItem(BaseModel):
    answer: int | None
    explanation: str
    awarded: int | None


class SheetOut(BaseModel):
    """Ce que voit l'élève."""

    id: uuid.UUID
    course_id: uuid.UUID | None  # pour afficher les images importées avec l'énoncé
    kind: Kind
    title: str
    instructions: str
    due_at: datetime
    duration_minutes: int | None
    status: Status
    seconds_left: int | None
    questions: list[PublicItem] | None
    answers: list[int | str | None] | None
    mark: float | None
    feedback: str
    corrections: list[CorrectionItem] | None


Answer = StrictInt | Annotated[StrictStr, Field(max_length=5000)] | None


class AnswersIn(BaseModel):
    answers: Annotated[list[Answer], Field(max_length=40)]


class PublishIn(BaseModel):
    published: bool


class CopyOut(BaseModel):
    student_id: uuid.UUID
    student_name: str
    status: Status
    mark: float | None


class CopyDetail(CopyOut):
    course_id: uuid.UUID | None
    answers: list[int | str | None]
    awarded: list[int | None] | None
    feedback: str
    questions: list[ItemIn]


class GradeIn(BaseModel):
    points: dict[int, Annotated[int, Field(ge=0)]]
    feedback: Note = ""
