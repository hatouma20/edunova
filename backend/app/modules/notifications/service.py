import uuid
from collections.abc import Iterable

from sqlalchemy.orm import Session

from app.modules.notifications.models import Notification


def notify(db: Session, user_ids: Iterable[uuid.UUID], type: str, **params: str) -> None:
    """Ajoute à la transaction en cours : pas de notification sans l'action qui la justifie."""
    for user_id in set(user_ids):
        db.add(Notification(user_id=user_id, type=type, params=params))
