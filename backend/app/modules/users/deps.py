import secrets
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.errors import ApiError
from app.core.security import hash_token
from app.modules.users.models import AuthSession, User

SESSION_COOKIE = "edunova_session"
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}
# Seules routes ouvertes tant qu'un mot de passe temporaire n'a pas été remplacé.
ALLOWED_WITH_TEMPORARY_PASSWORD = {
    "/api/v1/auth/me",
    "/api/v1/auth/password",
    "/api/v1/auth/logout",
}

Db = Annotated[Session, Depends(get_db)]


@dataclass
class Auth:
    user: User
    session: AuthSession


def current_auth(request: Request, db: Db) -> Auth:
    token = request.cookies.get(SESSION_COOKIE)
    row = None
    if token:
        row = db.execute(
            select(AuthSession, User)
            .join(User, User.id == AuthSession.user_id)
            .where(
                AuthSession.token_hash == hash_token(token),
                AuthSession.expires_at > datetime.now(UTC),
                User.is_active,
            )
        ).first()
    if row is None:
        raise ApiError(401, "unauthenticated", "Authentication required")
    session, user = row
    if request.method not in SAFE_METHODS:
        sent = request.headers.get("X-CSRF-Token", "")
        if not secrets.compare_digest(sent.encode(), session.csrf_token.encode()):
            raise ApiError(403, "csrf_failed", "Missing or invalid CSRF token")
    if user.must_change_password and request.url.path not in ALLOWED_WITH_TEMPORARY_PASSWORD:
        raise ApiError(403, "password_change_required", "Choose a new password first")
    return Auth(user=user, session=session)


CurrentAuth = Annotated[Auth, Depends(current_auth)]


def current_user(auth: CurrentAuth) -> User:
    return auth.user


CurrentUser = Annotated[User, Depends(current_user)]


def require_role(*roles: str) -> Callable[[User], User]:
    """Le rôle vient toujours de la base, jamais de la requête."""

    def dependency(user: CurrentUser) -> User:
        if user.role not in roles:
            raise ApiError(403, "forbidden", "You are not allowed to do this")
        return user

    return dependency
