import uuid
from datetime import datetime, timedelta
from typing import Annotated, Literal

from pydantic import AwareDatetime, BaseModel, Field, StringConstraints, model_validator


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


class SlotOut(BaseModel):
    id: uuid.UUID
    starts_at: datetime
    ends_at: datetime
    capacity: int
    remaining: int
    mode: str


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


class LessonReviewIn(BaseModel):
    rating: Annotated[int, Field(ge=1, le=5)]
    comment: Annotated[str, StringConstraints(strip_whitespace=True, max_length=1000)] = ""
