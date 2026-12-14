import uuid
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy import func, select

from app.core.errors import ApiError
from app.modules.users import service
from app.modules.users.deps import Db, require_role
from app.modules.users.models import ADMIN_ROLES, User
from app.modules.users.schemas import UserOut, UserPage, UserStatusIn

router = APIRouter(prefix="/admin/users", tags=["admin"])
Admin = Annotated[User, Depends(require_role(*ADMIN_ROLES))]


@router.get("")
def list_users(
    _: Admin,
    request: Request,
    db: Db,
    role: Literal["super_admin", "admin", "teacher", "student", "parent"] | None = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> UserPage:
    query = select(User)
    if role:
        query = query.where(User.role == role)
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


@router.patch("/{user_id}")
def set_status(
    user_id: uuid.UUID, body: UserStatusIn, admin: Admin, request: Request, db: Db
) -> UserOut:
    user = db.get(User, user_id)
    if user is None:
        raise ApiError(404, "not_found", "User not found")
    if user.id == admin.id or (user.role in ADMIN_ROLES and admin.role != "super_admin"):
        raise ApiError(403, "forbidden", "You are not allowed to do this")
    user.is_active = body.is_active
    if not body.is_active:
        service.revoke_sessions(db, user.id)
    action = "admin.user_enabled" if body.is_active else "admin.user_suspended"
    service.audit(db, action, admin.id, str(user.id))
    db.commit()
    return service.to_out(user, request.app.state.settings.adult_age)
