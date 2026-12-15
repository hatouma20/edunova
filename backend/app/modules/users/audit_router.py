"""Journal d'activité pour l'administration : qui a fait quoi, sur quoi, et quand.

L'adresse IP est enregistrée pour les enquêtes mais n'est jamais affichée ici.
"""

import uuid
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import func, select

from app.modules.courses.models import Course
from app.modules.users.deps import Db, require_role
from app.modules.users.models import ADMIN_ROLES, AuditLog, User

router = APIRouter(prefix="/admin/audit", tags=["admin"])
Admin = Annotated[User, Depends(require_role(*ADMIN_ROLES))]


class AuditEntry(BaseModel):
    id: int
    action: str
    actor_name: str | None
    target_name: str | None
    created_at: datetime


class AuditPage(BaseModel):
    items: list[AuditEntry]
    total: int
    page: int
    page_size: int


def as_uuid(value: str | None) -> uuid.UUID | None:
    try:
        return uuid.UUID(value) if value else None
    except ValueError:
        return None


@router.get("")
def journal(
    _: Admin,
    db: Db,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 30,
) -> AuditPage:
    total = db.scalar(select(func.count()).select_from(AuditLog)) or 0
    rows = db.scalars(
        select(AuditLog)
        .order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    targets = {as_uuid(row.target) for row in rows} - {None}
    ids = {row.actor_id for row in rows if row.actor_id} | targets
    users = dict(db.execute(select(User.id, User.full_name).where(User.id.in_(ids))).all())
    courses = dict(db.execute(select(Course.id, Course.title).where(Course.id.in_(targets))).all())
    return AuditPage(
        items=[
            AuditEntry(
                id=row.id,
                action=row.action,
                actor_name=users.get(row.actor_id) if row.actor_id else None,
                target_name=users.get(target) or courses.get(target)
                if (target := as_uuid(row.target))
                else None,
                created_at=row.created_at,
            )
            for row in rows
        ],
        total=total,
        page=page,
        page_size=page_size,
    )
