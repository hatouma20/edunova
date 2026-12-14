"""Lien qui confirme qu'une adresse e-mail est bien celle du titulaire du compte."""

import logging
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, select
from sqlalchemy.orm import Session, sessionmaker

from app.core import mail
from app.core.config import Settings
from app.core.security import hash_token, new_token
from app.modules.users.models import EmailVerification, User

LIFETIME = timedelta(hours=24)
MESSAGES = {
    "fr": (
        "EduNova — confirmez votre adresse e-mail",
        "Bonjour {name},\n\nPour confirmer que cette adresse est la vôtre, connectez-vous puis "
        "ouvrez ce lien dans les 24 heures :\n{link}\n\nSi vous n'avez pas de compte EduNova, "
        "ignorez ce message.\n",
    ),
    "en": (
        "EduNova — confirm your e-mail address",
        "Hello {name},\n\nTo confirm that this address is yours, log in and open this link within "
        "24 hours:\n{link}\n\nIf you have no EduNova account, ignore this message.\n",
    ),
    "ar": (
        "EduNova — أكدوا بريدكم الإلكتروني",
        "مرحبا {name}،\n\nلتأكيد أن هذا العنوان لكم، سجلوا الدخول ثم افتحوا هذا الرابط خلال "
        "24 ساعة:\n{link}\n\nإذا لم يكن لكم حساب في EduNova، تجاهلوا هذه الرسالة.\n",
    ),
}

logger = logging.getLogger(__name__)


def cancel(db: Session, user_id: uuid.UUID) -> None:
    db.execute(delete(EmailVerification).where(EmailVerification.user_id == user_id))


def send_link(factory: sessionmaker[Session], settings: Settings, user_id: uuid.UUID) -> None:
    """Après la réponse : un serveur d'e-mails lent ou absent ne bloque personne."""
    with factory() as db:
        user = db.scalar(select(User).where(User.id == user_id).with_for_update())
        if user is None or user.email is None or user.email_verified_at is not None:
            return
        token = new_token()
        row = db.get(EmailVerification, user.id) or EmailVerification(user_id=user.id)
        row.token_hash = hash_token(token)
        row.expires_at = datetime.now(UTC) + LIFETIME
        db.add(row)
        db.commit()
        address = user.email
        subject, text = MESSAGES[user.locale]
        link = f"{settings.public_url.rstrip('/')}/verify-email#token={token}"
        body = text.format(name=user.full_name, link=link)
    try:
        mail.send(settings, address, subject, body)
    except OSError as error:  # smtplib.SMTPException en hérite
        logger.warning("E-mail de confirmation non envoyé : %s", type(error).__name__)
