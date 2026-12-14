"""Adresse e-mail d'un compte : la confirmer, ou la corriger."""

import uuid
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Request
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.core import mail
from app.core.errors import ApiError
from app.core.security import hash_token, verify_password
from app.modules.users import service, verification
from app.modules.users.auth_router import client_ip
from app.modules.users.deps import CurrentUser, Db
from app.modules.users.models import EmailVerification

router = APIRouter(prefix="/auth/email", tags=["auth"])


class ChangeIn(BaseModel):
    email: EmailStr
    password: Annotated[str, Field(max_length=128)]


class VerifyIn(BaseModel):
    token: Annotated[str, Field(min_length=10, max_length=100)]


def send(request: Request, tasks: BackgroundTasks, user_id: uuid.UUID) -> None:
    state = request.app.state
    state.verification_limiter.check(str(user_id))
    state.verification_limiter.hit(str(user_id))
    tasks.add_task(verification.send_link, state.session_factory, state.settings, user_id)


@router.post("/verification", status_code=202)
def ask(user: CurrentUser, request: Request, tasks: BackgroundTasks) -> None:
    if not mail.enabled(request.app.state.settings):
        raise ApiError(404, "not_found", "Not found")
    if user.email is None or user.email_verified_at is not None:
        raise ApiError(409, "nothing_to_verify", "There is no address to verify")
    send(request, tasks, user.id)


@router.post("/verify", status_code=204)
def verify(body: VerifyIn, user: CurrentUser, request: Request, db: Db) -> None:
    """Exige la session du compte : recevoir le message ne suffit pas."""
    row = db.scalar(
        select(EmailVerification).where(
            EmailVerification.user_id == user.id,
            EmailVerification.token_hash == hash_token(body.token),
            EmailVerification.expires_at > datetime.now(UTC),
        )
    )
    if row is None:
        raise ApiError(400, "verification_link_invalid", "This link is no longer valid")
    user.email_verified_at = datetime.now(UTC)
    db.delete(row)
    service.audit(db, "user.email_verified", user.id, ip=client_ip(request))
    db.commit()


@router.post("", status_code=204)
def change(
    body: ChangeIn, user: CurrentUser, request: Request, db: Db, tasks: BackgroundTasks
) -> None:
    if user.email is None:  # compte enfant : il n'en a pas
        raise ApiError(403, "forbidden", "You are not allowed to do this")
    limiter = request.app.state.login_limiter
    key = f"password|{user.id}"
    limiter.check(key)
    if not verify_password(user.password_hash, body.password):
        limiter.hit(key)
        raise ApiError(403, "invalid_credentials", "Wrong current password")
    email = body.email.lower()
    if email == user.email:
        return
    user.email = email
    user.email_verified_at = None
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise ApiError(409, "identifier_taken", "This identifier is already used") from exc
    service.cancel_reset(db, user.id)
    verification.cancel(db, user.id)
    service.audit(db, "user.email_changed", user.id, ip=client_ip(request))
    db.commit()
    if mail.enabled(request.app.state.settings):
        send(request, tasks, user.id)
