import uuid
from datetime import datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query
from pydantic import AfterValidator, BaseModel, Field, HttpUrl, StringConstraints, model_validator
from sqlalchemy import Row, Select, func, select

from app.core.errors import ApiError
from app.modules.booking.models import Booking, Review, TeacherSlot
from app.modules.catalog.data import CODES
from app.modules.notifications.service import notify
from app.modules.teachers.models import TeacherPhoto, TeacherProfile
from app.modules.users import service
from app.modules.users.deps import Db, require_role
from app.modules.users.models import ADMIN_ROLES, User

router = APIRouter(tags=["teachers"])
Teacher = Annotated[User, Depends(require_role("teacher"))]
Admin = Annotated[User, Depends(require_role(*ADMIN_ROLES))]
Mode = Literal["online", "in_person", "both"]
# Champs relus par un administrateur : les modifier masque le profil jusqu'à validation.
REVIEWED_FIELDS = ("headline", "bio", "diplomas", "video_url")


def known(group: str) -> AfterValidator:
    def check(value: str) -> str:
        if value not in CODES[group]:
            raise ValueError("unknown code")
        return value

    return AfterValidator(check)


Text = StringConstraints(strip_whitespace=True, max_length=2000)


class ProfileIn(BaseModel):
    headline: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=120)]
    bio: Annotated[str, Text]
    diplomas: Annotated[str, Text]
    experience_years: Annotated[int, Field(ge=0, le=60)]
    subjects: Annotated[list[Annotated[str, known("subjects")]], Field(min_length=1, max_length=8)]
    levels: Annotated[list[Annotated[str, known("levels")]], Field(min_length=1, max_length=13)]
    languages: Annotated[list[Literal["ar", "fr", "en"]], Field(min_length=1, max_length=3)]
    price_millimes: Annotated[int, Field(ge=0, le=1_000_000)]
    mode: Mode
    governorate: Annotated[str, known("governorates")] | None = None
    video_url: HttpUrl | None = None

    @model_validator(mode="after")
    def in_person_needs_a_place(self) -> "ProfileIn":
        if self.mode != "online" and self.governorate is None:
            raise ValueError("governorate required for in-person lessons")
        return self


class ProfileOut(BaseModel):
    id: uuid.UUID
    full_name: str
    headline: str
    bio: str
    diplomas: str
    experience_years: int
    subjects: list[str]
    levels: list[str]
    languages: list[str]
    price_millimes: int
    mode: str
    governorate: str | None
    video_url: str | None
    photo_url: str | None
    status: str
    rating: float | None
    review_count: int


class ProfilePage(BaseModel):
    items: list[ProfileOut]
    total: int
    page: int
    page_size: int


class ReviewOut(BaseModel):
    rating: int
    comment: str
    created_at: datetime


class ReviewIn(BaseModel):
    approve: bool


_ratings = (
    select(
        TeacherSlot.teacher_id,
        func.avg(Review.rating).label("rating"),
        func.count().label("review_count"),
    )
    .join(Booking, Booking.slot_id == TeacherSlot.id)
    .join(Review, Review.booking_id == Booking.id)
    .group_by(TeacherSlot.teacher_id)
    .subquery()
)


def profiles_query() -> Select[TeacherProfile, str, float | None, int | None, str | None]:
    return (
        select(
            TeacherProfile,
            User.full_name,
            _ratings.c.rating,
            _ratings.c.review_count,
            TeacherPhoto.version,
        )
        .join(User, User.id == TeacherProfile.user_id)
        .outerjoin(_ratings, _ratings.c.teacher_id == TeacherProfile.user_id)
        .outerjoin(TeacherPhoto, TeacherPhoto.user_id == TeacherProfile.user_id)
        .where(User.is_active)
    )


def to_out(row: Row[TeacherProfile, str, float | None, int | None, str | None]) -> ProfileOut:
    profile, full_name, rating, review_count, photo = row
    photo_url = f"/api/v1/teachers/{profile.user_id}/photo?v={photo}" if photo else None
    data = {
        field: getattr(profile, field)
        for field in ProfileOut.model_fields
        if hasattr(profile, field)
    }
    return ProfileOut(
        id=profile.user_id,
        full_name=full_name,
        rating=None if rating is None else round(float(rating), 1),
        review_count=review_count or 0,
        photo_url=photo_url,
        **data,
    )


def own_profile(db: Db, user_id: uuid.UUID) -> ProfileOut:
    row = db.execute(profiles_query().where(TeacherProfile.user_id == user_id)).first()
    if row is None:
        raise ApiError(404, "not_found", "Profile not found")
    return to_out(row)


@router.get("/teacher/profile")
def get_profile(teacher: Teacher, db: Db) -> ProfileOut:
    return own_profile(db, teacher.id)


@router.put("/teacher/profile")
def save_profile(body: ProfileIn, teacher: Teacher, db: Db) -> ProfileOut:
    data = body.model_dump(mode="json")
    profile = db.get(TeacherProfile, teacher.id)
    if profile is None:
        db.add(TeacherProfile(user_id=teacher.id, status="pending", **data))
    else:
        rewritten = any(getattr(profile, field) != data[field] for field in REVIEWED_FIELDS)
        for field, value in data.items():
            setattr(profile, field, value)
        if rewritten or profile.status == "rejected":
            profile.status = "pending"
    db.commit()
    return own_profile(db, teacher.id)


@router.get("/teachers")
def search(
    db: Db,
    subject: str | None = None,
    level: str | None = None,
    language: str | None = None,
    governorate: str | None = None,
    mode: Literal["online", "in_person"] | None = None,
    max_price_millimes: Annotated[int | None, Query(ge=0)] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=50)] = 12,
) -> ProfilePage:
    query = profiles_query().where(TeacherProfile.status == "approved")
    if subject:
        query = query.where(TeacherProfile.subjects.any_() == subject)
    if level:
        query = query.where(TeacherProfile.levels.any_() == level)
    if language:
        query = query.where(TeacherProfile.languages.any_() == language)
    if governorate:
        query = query.where(TeacherProfile.governorate == governorate)
    if mode:
        query = query.where(TeacherProfile.mode.in_([mode, "both"]))
    if max_price_millimes is not None:
        query = query.where(TeacherProfile.price_millimes <= max_price_millimes)
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = db.execute(
        query.order_by(User.full_name, User.id).offset((page - 1) * page_size).limit(page_size)
    )
    return ProfilePage(
        items=[to_out(row) for row in rows], total=total, page=page, page_size=page_size
    )


@router.get("/teachers/{teacher_id}")
def public_profile(teacher_id: uuid.UUID, db: Db) -> ProfileOut:
    profile = own_profile(db, teacher_id)
    if profile.status != "approved":
        raise ApiError(404, "not_found", "Profile not found")
    return profile


@router.get("/teachers/{teacher_id}/reviews")
def reviews(teacher_id: uuid.UUID, db: Db) -> list[ReviewOut]:
    public_profile(teacher_id, db)
    rows = db.scalars(
        select(Review)
        .join(Booking, Booking.id == Review.booking_id)
        .join(TeacherSlot, TeacherSlot.id == Booking.slot_id)
        .where(TeacherSlot.teacher_id == teacher_id)
        .order_by(Review.created_at.desc())
        .limit(50)
    )
    # Aucun nom d'auteur : les élèves peuvent être mineurs.
    return [ReviewOut(rating=r.rating, comment=r.comment, created_at=r.created_at) for r in rows]


@router.get("/admin/teachers")
def profiles_to_review(
    _: Admin, db: Db, status: Literal["pending", "approved", "rejected"] = "pending"
) -> list[ProfileOut]:
    rows = db.execute(
        profiles_query()
        .where(TeacherProfile.status == status)
        .order_by(TeacherProfile.updated_at)
        .limit(100)
    )
    return [to_out(row) for row in rows]


@router.post("/admin/teachers/{teacher_id}/review")
def review_profile(teacher_id: uuid.UUID, body: ReviewIn, admin: Admin, db: Db) -> ProfileOut:
    profile = db.get(TeacherProfile, teacher_id)
    if profile is None:
        raise ApiError(404, "not_found", "Profile not found")
    profile.status = "approved" if body.approve else "rejected"
    notify(db, [teacher_id], f"profile_{profile.status}")
    service.audit(db, f"admin.profile_{profile.status}", admin.id, str(teacher_id))
    db.commit()
    return own_profile(db, teacher_id)
