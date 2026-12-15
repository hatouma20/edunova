import secrets
import uuid
from datetime import UTC, date, datetime, timedelta

from sqlalchemy import delete, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.core.security import DUMMY_HASH, hash_password, hash_token, new_token, verify_password
from app.modules.users.models import AuditLog, AuthSession, PasswordReset, User
from app.modules.users.schemas import UserOut


def age_of(birth_date: date, today: date | None = None) -> int:
    today = today or date.today()
    before_birthday = (today.month, today.day) < (birth_date.month, birth_date.day)
    return today.year - birth_date.year - before_birthday


def to_out(user: User, adult_age: int) -> UserOut:
    return UserOut(
        id=user.id,
        email=user.email,
        username=user.username,
        full_name=user.full_name,
        role=user.role,
        level=user.level,
        locale=user.locale,
        is_active=user.is_active,
        is_minor=user.birth_date is not None and age_of(user.birth_date) < adult_age,
        must_change_password=user.must_change_password,
        email_verified=user.email_verified_at is not None,
    )


def add_user(db: Session, *, password: str, **fields: object) -> User:
    """Ajoute un utilisateur sans valider la transaction."""
    user = User(password_hash=hash_password(password), **fields)
    db.add(user)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise ApiError(409, "identifier_taken", "This identifier is already used") from exc
    return user


def create_admin(db: Session, email: str, password: str, full_name: str) -> User:
    user = add_user(
        db, email=email.lower(), password=password, full_name=full_name, role="super_admin"
    )
    audit(db, "admin.created", None, str(user.id))
    db.commit()
    return user


# Sans les caractères que l'on confond en recopiant (i, l, 1, o, 0).
TEMPORARY_ALPHABET = "abcdefghjkmnpqrstuvwxyz23456789"


def temporary_password() -> str:
    return "".join(secrets.choice(TEMPORARY_ALPHABET) for _ in range(12))


def set_password(db: Session, user: User, password: str) -> None:
    """Remplace un mot de passe oublié et ferme toutes les sessions, sans valider."""
    user.password_hash = hash_password(password)
    user.must_change_password = False
    revoke_sessions(db, user.id)
    cancel_reset(db, user.id)


def cancel_reset(db: Session, user_id: uuid.UUID) -> None:
    """Un lien envoyé par e-mail ne survit pas à un changement de mot de passe."""
    db.execute(delete(PasswordReset).where(PasswordReset.user_id == user_id))


def find_user(db: Session, identifier: str) -> User | None:
    value = identifier.strip().lower()
    return db.scalar(select(User).where(or_(User.email == value, User.username == value)))


def authenticate(db: Session, identifier: str, password: str) -> User | None:
    user = find_user(db, identifier)
    if user is None:
        verify_password(DUMMY_HASH, password)
        return None
    if not verify_password(user.password_hash, password) or not user.is_active:
        return None
    return user


def open_session(db: Session, user: User, ttl_hours: int) -> tuple[str, str]:
    now = datetime.now(UTC)
    db.execute(
        delete(AuthSession).where(AuthSession.user_id == user.id, AuthSession.expires_at < now)
    )
    token, csrf = new_token(), new_token()
    db.add(
        AuthSession(
            user_id=user.id,
            token_hash=hash_token(token),
            csrf_token=csrf,
            expires_at=now + timedelta(hours=ttl_hours),
        )
    )
    return token, csrf


def revoke_sessions(db: Session, user_id: uuid.UUID, keep: uuid.UUID | None = None) -> None:
    query = delete(AuthSession).where(AuthSession.user_id == user_id)
    if keep:
        query = query.where(AuthSession.id != keep)
    db.execute(query)


def audit(
    db: Session,
    action: str,
    actor_id: uuid.UUID | None,
    target: str | None = None,
    ip: str | None = None,
) -> None:
    db.add(AuditLog(action=action, actor_id=actor_id, target=target, ip=ip))
