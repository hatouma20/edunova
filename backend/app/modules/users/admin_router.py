import uuid
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy import func, or_, select

from app.core.errors import ApiError
from app.modules.users import deletion, service
from app.modules.users.deps import Db, require_role
from app.modules.users.models import ADMIN_ROLES, User
from app.modules.users.schemas import (
    DeletionImpactOut,
    TemporaryPasswordOut,
    UserOut,
    UserPage,
    UserStatusIn,
)

router = APIRouter(prefix="/admin/users", tags=["admin"])
Admin = Annotated[User, Depends(require_role(*ADMIN_ROLES))]


@router.get("")
def list_users(
    _: Admin,
    request: Request,
    db: Db,
    role: Literal["super_admin", "admin", "teacher", "student", "parent"] | None = None,
    q: Annotated[str | None, Query(max_length=80)] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> UserPage:
    query = select(User)
    if role:
        query = query.where(User.role == role)
    if q and q.strip():
        escaped = q.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        like = f"%{escaped}%"
        query = query.where(
            or_(
                User.full_name.ilike(like, escape="\\"),
                User.email.ilike(like, escape="\\"),
                User.username.ilike(like, escape="\\"),
            )
        )
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    users = db.scalars(
        query.order_by(User.created_at.desc(), User.id)
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    adult_age = request.app.state.settings.adult_age
    return UserPage(
        items=[service.to_out(user, adult_age) for user in users],
        total=total,
        page=page,
        page_size=page_size,
    )


def manageable(db: Db, admin: User, user_id: uuid.UUID) -> User:
    """Jamais soi-même ; un autre administrateur seulement pour le super administrateur."""
    user = db.get(User, user_id)
    if user is None:
        raise ApiError(404, "not_found", "User not found")
    if user.id == admin.id or (user.role in ADMIN_ROLES and admin.role != "super_admin"):
        raise ApiError(403, "forbidden", "You are not allowed to do this")
    return user


@router.patch("/{user_id}")
def set_status(
    user_id: uuid.UUID, body: UserStatusIn, admin: Admin, request: Request, db: Db
) -> UserOut:
    user = manageable(db, admin, user_id)
    user.is_active = body.is_active
    if not body.is_active:
        service.revoke_sessions(db, user.id)
    action = "admin.user_enabled" if body.is_active else "admin.user_suspended"
    service.audit(db, action, admin.id, str(user.id))
    db.commit()
    return service.to_out(user, request.app.state.settings.adult_age)


@router.post("/{user_id}/password")
def reset_password(user_id: uuid.UUID, admin: Admin, db: Db) -> TemporaryPasswordOut:
    """Il n'y a pas d'e-mail : l'administrateur transmet ce mot de passe, affiché une seule fois."""
    user = manageable(db, admin, user_id)
    password = service.temporary_password()
    service.set_password(db, user, password)
    user.must_change_password = True
    service.audit(db, "admin.password_reset", admin.id, str(user.id))
    db.commit()
    return TemporaryPasswordOut(password=password)


def deletable_teacher(db: Db, admin: User, user_id: uuid.UUID) -> User:
    """Les élèves et les parents suppriment eux-mêmes leur compte."""
    user = manageable(db, admin, user_id)
    if user.role != "teacher":
        raise ApiError(403, "forbidden", "You are not allowed to do this")
    return user


@router.get("/{user_id}/deletion")
def deletion_impact(user_id: uuid.UUID, admin: Admin, db: Db) -> DeletionImpactOut:
    return DeletionImpactOut(**deletion.impact(db, deletable_teacher(db, admin, user_id)))


@router.delete("/{user_id}", status_code=204)
def delete_teacher(user_id: uuid.UUID, admin: Admin, request: Request, db: Db) -> None:
    teacher = deletable_teacher(db, admin, user_id)
    deletion.delete_account(db, teacher, admin, request.app.state.settings.adult_age)
    db.commit()
