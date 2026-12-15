from fastapi import APIRouter, BackgroundTasks, Request, Response

from app.core import mail
from app.core.errors import ApiError
from app.core.security import hash_password, verify_password
from app.modules.users import deletion, export, service, verification
from app.modules.users.deps import SESSION_COOKIE, CurrentAuth, Db
from app.modules.users.models import ADMIN_ROLES, User
from app.modules.users.schemas import (
    LoginIn,
    PasswordChangeIn,
    PasswordConfirmIn,
    ProfileIn,
    RegisterIn,
    SessionOut,
)

router = APIRouter(prefix="/auth", tags=["auth"])


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def start_session(request: Request, response: Response, db: Db, user: User) -> SessionOut:
    settings = request.app.state.settings
    token, csrf = service.open_session(db, user, settings.session_ttl_hours)
    db.commit()
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=settings.session_ttl_hours * 3600,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
    )
    return SessionOut(user=service.to_out(user, settings.adult_age), csrf_token=csrf)


@router.post("/register", status_code=201)
def register(
    body: RegisterIn, request: Request, response: Response, db: Db, tasks: BackgroundTasks
) -> SessionOut:
    limiter = request.app.state.registration_limiter
    limiter.check(client_ip(request))
    limiter.hit(client_ip(request))
    if body.role == "student":
        if body.birth_date is None:
            raise ApiError(422, "birth_date_required", "Students must give their birth date")
        if service.age_of(body.birth_date) < request.app.state.settings.adult_age:
            raise ApiError(422, "parent_required", "A parent must create this account")
    user = service.add_user(
        db,
        email=body.email.lower(),
        password=body.password,
        full_name=body.full_name,
        role=body.role,
        birth_date=body.birth_date if body.role == "student" else None,
        level=body.level if body.role == "student" else None,
        locale=body.locale,
    )
    service.audit(db, "user.registered", user.id, ip=client_ip(request))
    session = start_session(request, response, db, user)
    state = request.app.state
    if mail.enabled(state.settings):
        tasks.add_task(verification.send_link, state.session_factory, state.settings, user.id)
    return session


@router.post("/login")
def login(body: LoginIn, request: Request, response: Response, db: Db) -> SessionOut:
    limiter = request.app.state.login_limiter
    key = f"{client_ip(request)}|{body.identifier.strip().lower()}"
    limiter.check(key)
    user = service.authenticate(db, body.identifier, body.password)
    if user is None:
        limiter.hit(key)
        raise ApiError(401, "invalid_credentials", "Wrong identifier or password")
    limiter.reset(key)
    service.audit(db, "user.login", user.id, ip=client_ip(request))
    return start_session(request, response, db, user)


@router.post("/logout", status_code=204)
def logout(auth: CurrentAuth, response: Response, db: Db) -> None:
    db.delete(auth.session)
    db.commit()
    response.delete_cookie(SESSION_COOKIE)


@router.get("/me")
def me(auth: CurrentAuth, request: Request) -> SessionOut:
    return SessionOut(
        user=service.to_out(auth.user, request.app.state.settings.adult_age),
        csrf_token=auth.session.csrf_token,
    )


@router.get("/export")
def export_my_data(auth: CurrentAuth, request: Request, db: Db) -> Response:
    service.audit(db, "user.data_exported", auth.user.id, ip=client_ip(request))
    db.commit()
    return export.download(db, auth.user)


@router.patch("/me")
def update_me(body: ProfileIn, auth: CurrentAuth, request: Request, db: Db) -> SessionOut:
    if body.level is not None and auth.user.role != "student":
        raise ApiError(422, "level_for_students", "Only students have a school level")
    for field, value in body.model_dump(exclude_none=True).items():
        setattr(auth.user, field, value)
    db.commit()
    return me(auth, request)


@router.post("/password", status_code=204)
def change_password(body: PasswordChangeIn, auth: CurrentAuth, request: Request, db: Db) -> None:
    limiter = request.app.state.login_limiter
    key = f"password|{auth.user.id}"
    limiter.check(key)
    if not verify_password(auth.user.password_hash, body.current_password):
        limiter.hit(key)
        raise ApiError(403, "invalid_credentials", "Wrong current password")
    if body.new_password == body.current_password:
        raise ApiError(422, "password_unchanged", "Choose a different password")
    auth.user.password_hash = hash_password(body.new_password)
    auth.user.must_change_password = False
    service.revoke_sessions(db, auth.user.id, keep=auth.session.id)
    service.cancel_reset(db, auth.user.id)
    service.audit(db, "user.password_changed", auth.user.id, ip=client_ip(request))
    db.commit()


@router.post("/delete-account", status_code=204)
def delete_account(
    body: PasswordConfirmIn, auth: CurrentAuth, request: Request, response: Response, db: Db
) -> None:
    """Immédiat et définitif, pour un adulte qui n'a pas d'élèves à prévenir."""
    user, adult_age = auth.user, request.app.state.settings.adult_age
    if user.role == "teacher":
        raise ApiError(403, "ask_administrator", "Ask the administrator to delete this account")
    if user.role in ADMIN_ROLES:
        raise ApiError(403, "forbidden", "You are not allowed to do this")
    if service.to_out(user, adult_age).is_minor:
        raise ApiError(403, "ask_parent", "A parent manages this account")
    limiter = request.app.state.login_limiter
    key = f"password|{user.id}"
    limiter.check(key)
    if not verify_password(user.password_hash, body.password):
        limiter.hit(key)
        raise ApiError(403, "invalid_credentials", "Wrong current password")
    deletion.delete_account(db, user, None, adult_age)
    db.commit()
    response.delete_cookie(SESSION_COOKIE)
