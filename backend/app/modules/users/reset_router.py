"""Mot de passe oublié par e-mail : un lien à usage unique, valable trente minutes."""

import logging
from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Request
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.core import mail
from app.core.config import Settings
from app.core.errors import ApiError
from app.core.security import hash_token, new_token
from app.modules.users import service
from app.modules.users.auth_router import client_ip
from app.modules.users.deps import Db
from app.modules.users.models import ADMIN_ROLES, PasswordReset, User
from app.modules.users.schemas import Password

LIFETIME = timedelta(minutes=30)
MESSAGES = {
    "fr": (
        "EduNova — nouveau mot de passe",
        "Bonjour {name},\n\nPour choisir un nouveau mot de passe, ouvrez ce lien dans les "
        "30 minutes :\n{link}\n\nSi vous n'avez rien demandé, ignorez ce message : "
        "votre mot de passe ne change pas.\n",
    ),
    "en": (
        "EduNova — new password",
        "Hello {name},\n\nTo choose a new password, open this link within 30 minutes:\n{link}\n\n"
        "If you did not ask for this, ignore this message: your password stays the same.\n",
    ),
    "ar": (
        "EduNova — كلمة سر جديدة",
        "مرحبا {name}،\n\nلاختيار كلمة سر جديدة، افتحوا هذا الرابط خلال 30 دقيقة:\n{link}\n\n"
        "إذا لم تطلبوا ذلك، تجاهلوا هذه الرسالة: لن تتغير كلمة السر.\n",
    ),
}

router = APIRouter(prefix="/auth/password-reset", tags=["auth"])
logger = logging.getLogger(__name__)


class RequestIn(BaseModel):
    email: EmailStr


class ConfirmIn(BaseModel):
    token: Annotated[str, Field(min_length=10, max_length=100)]
    new_password: Password


@router.get("")
def availability(request: Request) -> dict[str, bool]:
    return {"enabled": mail.enabled(request.app.state.settings)}


def send_link(factory: sessionmaker[Session], settings: Settings, email: str) -> None:
    """Après la réponse : sa durée ne dit pas si l'adresse a un compte."""
    with factory() as db:
        user = db.scalar(
            select(User)
            .where(
                User.email == email,
                # Une adresse jamais confirmée est peut-être celle d'un inconnu.
                User.email_verified_at.is_not(None),
                User.is_active,
                User.role.not_in(ADMIN_ROLES),
            )
            .with_for_update()
        )
        if user is None:
            return
        token = new_token()
        reset = db.get(PasswordReset, user.id) or PasswordReset(user_id=user.id)
        reset.token_hash = hash_token(token)
        reset.expires_at = datetime.now(UTC) + LIFETIME
        db.add(reset)
        service.audit(db, "user.password_reset_requested", user.id)
        db.commit()
        subject, text = MESSAGES[user.locale]
        # Après le « # », le jeton n'apparaît dans aucun journal de serveur.
        link = f"{settings.public_url.rstrip('/')}/reset-password#token={token}"
        body = text.format(name=user.full_name, link=link)
    try:
        mail.send(settings, email, subject, body)
    except OSError as error:  # smtplib.SMTPException en hérite
        logger.warning("E-mail de réinitialisation non envoyé : %s", type(error).__name__)


@router.post("", status_code=202)
def ask(body: RequestIn, request: Request, tasks: BackgroundTasks) -> None:
    state = request.app.state
    if not mail.enabled(state.settings):
        raise ApiError(404, "not_found", "Not found")
    email = body.email.lower()
    for limiter, key in (
        (state.reset_ip_limiter, client_ip(request)),
        (state.reset_address_limiter, email),
    ):
        limiter.check(key)
        limiter.hit(key)
    tasks.add_task(send_link, state.session_factory, state.settings, email)


@router.post("/confirm", status_code=204)
def confirm(body: ConfirmIn, request: Request, db: Db) -> None:
    row = db.execute(
        select(PasswordReset, User)
        .join(User, User.id == PasswordReset.user_id)
        .where(
            PasswordReset.token_hash == hash_token(body.token),
            PasswordReset.expires_at > datetime.now(UTC),
            User.is_active,
        )
        .with_for_update()
    ).first()
    if row is None:
        raise ApiError(400, "reset_link_invalid", "This link is no longer valid")
    _, user = row
    service.set_password(db, user, body.new_password)  # ferme les sessions et retire le lien
    service.audit(db, "user.password_reset", user.id, ip=client_ip(request))
    request.app.state.login_limiter.reset(f"{client_ip(request)}|{user.email}")
    db.commit()
