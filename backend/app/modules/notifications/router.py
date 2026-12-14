from datetime import UTC, datetime

from fastapi import APIRouter
from pydantic import BaseModel
from sqlalchemy import func, select, update

from app.modules.notifications.models import Notification
from app.modules.users.deps import CurrentUser, Db

router = APIRouter(prefix="/notifications", tags=["notifications"])


class NotificationOut(BaseModel):
    id: int
    type: str
    params: dict[str, str]
    read: bool
    created_at: datetime


class NotificationList(BaseModel):
    items: list[NotificationOut]
    unread: int


@router.get("")
def list_notifications(user: CurrentUser, db: Db) -> NotificationList:
    mine = Notification.user_id == user.id
    rows = db.scalars(select(Notification).where(mine).order_by(Notification.id.desc()).limit(50))
    unread = db.scalar(
        select(func.count()).select_from(Notification).where(mine, Notification.read_at.is_(None))
    )
    items = [
        NotificationOut(
            id=row.id,
            type=row.type,
            params=row.params,
            read=row.read_at is not None,
            created_at=row.created_at,
        )
        for row in rows
    ]
    return NotificationList(items=items, unread=unread or 0)


@router.post("/read", status_code=204)
def mark_all_read(user: CurrentUser, db: Db) -> None:
    db.execute(
        update(Notification)
        .where(Notification.user_id == user.id, Notification.read_at.is_(None))
        .values(read_at=datetime.now(UTC))
    )
    db.commit()
