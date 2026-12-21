"""Bibliothèque publique : documents, livres et vidéos de l'administration et des enseignants.

Tout compte connecté peut lire. Un élève qui a choisi sa classe ne voit que celle-ci.
"""

import uuid
from datetime import datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, Request, Response
from pydantic import AfterValidator, BaseModel, HttpUrl, StringConstraints
from sqlalchemy import ColumnElement, func, or_, select

from app.core.errors import ApiError
from app.core.pdf import pdf_response
from app.modules.catalog.data import CODES
from app.modules.courses.attachments import safe_filename
from app.modules.resources.cover import first_page_jpeg
from app.modules.resources.models import Resource
from app.modules.teachers.models import TeacherProfile
from app.modules.users import service
from app.modules.users.deps import CurrentUser, Db, require_role
from app.modules.users.models import ADMIN_ROLES, User

router = APIRouter(tags=["resources"])
Publisher = Annotated[User, Depends(require_role("teacher", *ADMIN_ROLES))]
Admin = Annotated[User, Depends(require_role(*ADMIN_ROLES))]
NOT_FOUND = ApiError(404, "not_found", "Not found")
MAX_SIZE = 30 * 1024 * 1024
TEACHER_QUOTA = 100 * 1024 * 1024
KINDS = ("document", "book", "video")


def known(group: str) -> AfterValidator:
    def check(value: str) -> str:
        if value not in CODES[group]:
            raise ValueError("unknown code")
        return value

    return AfterValidator(check)


Subject = Annotated[str, known("subjects")]
Level = Annotated[str, known("levels")]
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=160)]
Description = Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)]


class ResourceOut(BaseModel):
    id: uuid.UUID
    kind: str
    title: str
    description: str | None
    subject: str
    level: str
    size: int | None
    url: str | None
    author_name: str
    by_admin: bool
    hidden: bool
    mine: bool
    created_at: datetime


class ResourcePage(BaseModel):
    items: list[ResourceOut]
    total: int
    page: int
    page_size: int
    counts: dict[str, int]  # par type, pour les onglets, avec les mêmes filtres sauf le type


class VideoIn(BaseModel):
    title: Title
    description: Description | None = None
    subject: Subject
    level: Level
    url: HttpUrl


class HiddenIn(BaseModel):
    hidden: bool


def to_out(resource: Resource, author: User, viewer: User) -> ResourceOut:
    return ResourceOut(
        id=resource.id,
        kind=resource.kind,
        title=resource.title,
        description=resource.description,
        subject=resource.subject,
        level=resource.level,
        size=resource.size,
        url=resource.url,
        author_name=author.full_name,
        by_admin=author.role in ADMIN_ROLES,
        hidden=resource.hidden,
        mine=resource.author_id == viewer.id,
        created_at=resource.created_at,
    )


def can_manage(resource: Resource, user: User) -> bool:
    return user.role in ADMIN_ROLES or resource.author_id == user.id


def ensure_may_publish(db: Db, user: User) -> None:
    if user.role == "teacher":
        profile = db.get(TeacherProfile, user.id)
        if not profile or profile.status != "approved":
            raise ApiError(403, "profile_not_approved", "Your profile must be approved first")


def filters(
    user: User,
    level: str | None,
    subject: str | None,
    by: str | None,
    q: str | None,
    mine: bool,
) -> list[ColumnElement[bool]]:
    rules: list[ColumnElement[bool]] = []
    if user.role in ADMIN_ROLES:
        pass  # l'administration voit aussi les contenus masqués
    elif mine:
        rules.append(Resource.author_id == user.id)
    else:
        rules.append(or_(Resource.hidden.is_(False), Resource.author_id == user.id))
    if user.role == "student" and user.level:
        level = user.level
    if level:
        rules.append(Resource.level == level)
    if subject:
        rules.append(Resource.subject == subject)
    if mine and user.role in ADMIN_ROLES:
        rules.append(Resource.author_id == user.id)
    if by == "admin":
        rules.append(User.role.in_(ADMIN_ROLES))
    elif by == "teacher":
        rules.append(User.role == "teacher")
    if q and q.strip():
        escaped = q.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        rules.append(Resource.title.ilike(f"%{escaped}%", escape="\\"))
    return rules


@router.get("/resources")
def list_resources(
    user: CurrentUser,
    db: Db,
    kind: Literal["document", "book", "video"] | None = None,
    level: str | None = None,
    subject: str | None = None,
    by: Literal["admin", "teacher"] | None = None,
    q: Annotated[str | None, Query(max_length=80)] = None,
    mine: bool = False,
    page: Annotated[int, Query(ge=1, le=10_000)] = 1,
    page_size: Annotated[int, Query(ge=1, le=50)] = 12,
) -> ResourcePage:
    rules = filters(user, level, subject, by, q, mine)
    base = select(Resource, User).join(User, User.id == Resource.author_id).where(*rules)
    counts = dict.fromkeys(KINDS, 0)
    grouped = (
        select(Resource.kind, func.count())
        .join(User, User.id == Resource.author_id)
        .where(*rules)
        .group_by(Resource.kind)
    )
    for name, number in db.execute(grouped):
        counts[name] = number
    query = base.where(Resource.kind == kind) if kind else base
    total = counts[kind] if kind else sum(counts.values())
    rows = db.execute(
        query.order_by(Resource.created_at.desc(), Resource.id)
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return ResourcePage(
        items=[to_out(resource, author, user) for resource, author in rows],
        total=total,
        page=page,
        page_size=page_size,
        counts=counts,
    )


async def pdf_body(request: Request) -> bytes:
    content_type = request.headers.get("content-type", "").split(";")[0].strip()
    if content_type != "application/pdf":
        raise ApiError(415, "not_a_pdf", "Only PDF files are accepted")
    data = bytearray()
    async for chunk in request.stream():
        data += chunk
        if len(data) > MAX_SIZE:
            raise ApiError(413, "resource_too_large", "The file is too large")
    if not data.startswith(b"%PDF-"):
        raise ApiError(415, "not_a_pdf", "Only PDF files are accepted")
    return bytes(data)


@router.post("/resources/files", status_code=201)
def publish_file(
    kind: Literal["document", "book"],
    title: Title,
    subject: Subject,
    level: Level,
    filename: str,
    user: Publisher,  # avant le corps : un inconnu ne doit rien pouvoir envoyer
    data: Annotated[bytes, Depends(pdf_body)],
    db: Db,
    description: Description | None = None,
) -> ResourceOut:
    ensure_may_publish(db, user)
    if user.role == "teacher":
        # Verrou sur l'enseignant : deux envois simultanés ne contournent pas le quota.
        db.execute(select(User.id).where(User.id == user.id).with_for_update())
        used = db.scalar(
            select(func.coalesce(func.sum(Resource.size), 0)).where(Resource.author_id == user.id)
        )
        if (used or 0) + len(data) > TEACHER_QUOTA:
            raise ApiError(409, "quota_exceeded", "Your storage space is full")
    resource = Resource(
        kind=kind,
        title=title,
        description=description or None,
        subject=subject,
        level=level,
        filename=safe_filename(filename),
        size=len(data),
        data=data,
        author_id=user.id,
    )
    db.add(resource)
    db.flush()
    service.audit(db, "resource.published", user.id, str(resource.id))
    db.commit()
    return to_out(resource, user, user)


@router.post("/resources/videos", status_code=201)
def publish_video(body: VideoIn, user: Publisher, db: Db) -> ResourceOut:
    ensure_may_publish(db, user)
    if body.url.scheme != "https":
        raise ApiError(422, "https_required", "Video links must use https")
    resource = Resource(
        kind="video",
        title=body.title,
        description=body.description or None,
        subject=body.subject,
        level=body.level,
        url=str(body.url),
        author_id=user.id,
    )
    db.add(resource)
    db.flush()
    service.audit(db, "resource.published", user.id, str(resource.id))
    db.commit()
    return to_out(resource, user, user)


def visible(db: Db, user: User, resource_id: uuid.UUID) -> tuple[Resource, User]:
    row = db.execute(
        select(Resource, User)
        .join(User, User.id == Resource.author_id)
        .where(Resource.id == resource_id)
    ).first()
    if row is None:
        raise NOT_FOUND
    resource, author = row
    if resource.hidden and not can_manage(resource, user):
        raise NOT_FOUND
    if user.role == "student" and user.level and resource.level != user.level:
        raise NOT_FOUND
    return resource, author


@router.get("/resources/{resource_id}/file", response_class=Response)
def download(resource_id: uuid.UUID, user: CurrentUser, db: Db, view: bool = False) -> Response:
    resource, _ = visible(db, user, resource_id)
    if resource.kind == "video" or resource.data is None:
        raise NOT_FOUND
    return pdf_response(resource.data, resource.filename or "document.pdf", view=view)


@router.get("/resources/{resource_id}/cover", response_class=Response)
def cover(resource_id: uuid.UUID, user: CurrentUser, db: Db) -> Response:
    """Première page du PDF, créée à la première demande puis gardée (les anciens livres aussi)."""
    resource, _ = visible(db, user, resource_id)
    if resource.kind == "video" or resource.data is None:
        raise NOT_FOUND
    if not resource.cover_done:
        resource.cover = first_page_jpeg(resource.data)
        resource.cover_done = True
        db.commit()
    if resource.cover is None:
        raise NOT_FOUND
    return Response(
        resource.cover,
        media_type="image/jpeg",
        headers={"Cache-Control": "private, max-age=3600", "X-Content-Type-Options": "nosniff"},
    )


@router.delete("/resources/{resource_id}", status_code=204)
def delete(resource_id: uuid.UUID, user: Publisher, db: Db) -> None:
    resource = db.get(Resource, resource_id)
    if resource is None or not can_manage(resource, user):
        raise NOT_FOUND
    service.audit(db, "resource.deleted", user.id, str(resource.id))
    db.delete(resource)
    db.commit()


@router.post("/resources/{resource_id}/hidden")
def set_hidden(resource_id: uuid.UUID, body: HiddenIn, admin: Admin, db: Db) -> ResourceOut:
    visible_row = db.execute(
        select(Resource, User)
        .join(User, User.id == Resource.author_id)
        .where(Resource.id == resource_id)
    ).first()
    if visible_row is None:
        raise NOT_FOUND
    resource, author = visible_row
    resource.hidden = body.hidden
    service.audit(
        db, "resource.hidden" if body.hidden else "resource.shown", admin.id, str(resource.id)
    )
    db.commit()
    return to_out(resource, author, admin)
