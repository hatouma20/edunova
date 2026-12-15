import uuid
from datetime import date
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, EmailStr, Field, StringConstraints

from app.modules.catalog.data import CODES

Locale = Literal["ar", "fr", "en"]
Password = Annotated[str, Field(min_length=10, max_length=128)]
FullName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=120)]
Username = Annotated[
    str,
    StringConstraints(strip_whitespace=True, to_lower=True, pattern=r"^[a-zA-Z0-9_.-]{3,32}$"),
]


def _plausible_birth_date(value: date) -> date:
    if not date(1900, 1, 1) < value < date.today():
        raise ValueError("implausible birth date")
    return value


BirthDate = Annotated[date, AfterValidator(_plausible_birth_date)]


def _known_level(value: str) -> str:
    if value not in CODES["levels"]:
        raise ValueError("unknown level")
    return value


LevelCode = Annotated[str, AfterValidator(_known_level)]


class RegisterIn(BaseModel):
    role: Literal["teacher", "student", "parent"]
    full_name: FullName
    email: EmailStr
    password: Password
    birth_date: BirthDate | None = None
    level: LevelCode | None = None  # élèves seulement
    locale: Locale = "fr"


class LoginIn(BaseModel):
    identifier: Annotated[str, Field(min_length=3, max_length=254)]
    password: Annotated[str, Field(max_length=128)]


class ProfileIn(BaseModel):
    full_name: FullName | None = None
    level: LevelCode | None = None
    locale: Locale | None = None


class ChildLevelIn(BaseModel):
    level: LevelCode


class PasswordChangeIn(BaseModel):
    current_password: Annotated[str, Field(max_length=128)]
    new_password: Password


class PasswordResetIn(BaseModel):
    new_password: Password


class PasswordConfirmIn(BaseModel):
    password: Annotated[str, Field(max_length=128)]


class DeletionImpactOut(BaseModel):
    courses: int
    students: int
    bookings: int


class TemporaryPasswordOut(BaseModel):
    password: str


class ChildIn(BaseModel):
    full_name: FullName
    username: Username
    password: Password
    birth_date: BirthDate
    level: LevelCode | None = None
    locale: Locale = "ar"


class UserOut(BaseModel):
    id: uuid.UUID
    email: str | None
    username: str | None
    full_name: str
    role: str
    level: str | None
    locale: str
    is_active: bool
    is_minor: bool
    must_change_password: bool
    email_verified: bool


class SessionOut(BaseModel):
    user: UserOut
    csrf_token: str


class UserPage(BaseModel):
    items: list[UserOut]
    total: int
    page: int
    page_size: int


class UserStatusIn(BaseModel):
    is_active: bool
