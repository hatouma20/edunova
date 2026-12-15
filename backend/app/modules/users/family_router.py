import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy import select

from app.core.errors import ApiError
from app.modules.users import export, service
from app.modules.users.deps import Db, require_role
from app.modules.users.models import ParentLink, User
from app.modules.users.schemas import ChildIn, ChildLevelIn, PasswordResetIn, UserOut

router = APIRouter(prefix="/family", tags=["family"])
Parent = Annotated[User, Depends(require_role("parent"))]


def own_child(db: Db, parent: User, child_id: uuid.UUID) -> User:
    """404 (et non 403) pour ne pas révéler l'existence des enfants d'autrui."""
    child = db.scalar(
        select(User)
        .join(ParentLink, ParentLink.child_id == User.id)
        .where(ParentLink.parent_id == parent.id, User.id == child_id)
    )
    if child is None:
        raise ApiError(404, "not_found", "Child not found")
    return child


@router.get("/children")
def list_children(parent: Parent, request: Request, db: Db) -> list[UserOut]:
    children = db.scalars(
        select(User)
        .join(ParentLink, ParentLink.child_id == User.id)
        .where(ParentLink.parent_id == parent.id)
        .order_by(User.created_at)
    )
    return [service.to_out(child, request.app.state.settings.adult_age) for child in children]


@router.post("/children", status_code=201)
def create_child(body: ChildIn, parent: Parent, request: Request, db: Db) -> UserOut:
    adult_age = request.app.state.settings.adult_age
    if service.age_of(body.birth_date) >= adult_age:
        raise ApiError(422, "not_a_minor", "Adults create their own account")
    child = service.add_user(
        db,
        username=body.username,
        password=body.password,
        full_name=body.full_name,
        role="student",
        birth_date=body.birth_date,
        level=body.level,
        locale=body.locale,
    )
    db.add(ParentLink(parent_id=parent.id, child_id=child.id))
    service.audit(db, "family.child_created", parent.id, str(child.id))
    db.commit()
    return service.to_out(child, adult_age)


@router.patch("/children/{child_id}")
def set_child_level(
    child_id: uuid.UUID, body: ChildLevelIn, parent: Parent, request: Request, db: Db
) -> UserOut:
    child = own_child(db, parent, child_id)
    child.level = body.level
    db.commit()
    return service.to_out(child, request.app.state.settings.adult_age)


@router.post("/children/{child_id}/password", status_code=204)
def reset_child_password(
    child_id: uuid.UUID, body: PasswordResetIn, parent: Parent, db: Db
) -> None:
    child = own_child(db, parent, child_id)
    service.set_password(db, child, body.new_password)
    service.audit(db, "family.child_password_reset", parent.id, str(child.id))
    db.commit()


@router.get("/children/{child_id}/export")
def export_child_data(child_id: uuid.UUID, parent: Parent, db: Db) -> Response:
    child = own_child(db, parent, child_id)
    service.audit(db, "family.child_data_exported", parent.id, str(child.id))
    db.commit()
    return export.download(db, child)
