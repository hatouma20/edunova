from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy.orm import sessionmaker

from app.core.config import Settings
from app.core.db import build_engine
from app.core.errors import register_error_handlers
from app.core.ratelimit import RateLimiter
from app.modules.ai.router import router as ai_router
from app.modules.assessments.router import router as assessments_router
from app.modules.assessments.teacher_router import router as teacher_assessments_router
from app.modules.booking.requests_router import router as requests_router
from app.modules.booking.router import router as booking_router
from app.modules.catalog.router import router as catalog_router
from app.modules.classroom.router import router as classroom_router
from app.modules.courses.attachments import router as attachments_router
from app.modules.courses.certificates import router as certificates_router
from app.modules.courses.images import router as images_router
from app.modules.courses.import_router import router as import_router
from app.modules.courses.library_router import router as library_router
from app.modules.courses.router import router as courses_router
from app.modules.courses.teacher_router import router as teacher_courses_router
from app.modules.dashboard.router import router as dashboard_router
from app.modules.health.router import router as health_router
from app.modules.moderation.router import router as moderation_router
from app.modules.notifications.router import router as notifications_router
from app.modules.resources.router import router as resources_router
from app.modules.rewards.router import router as rewards_router
from app.modules.teachers.photos import router as photos_router
from app.modules.teachers.router import router as teachers_router
from app.modules.teachers.students_router import router as students_router
from app.modules.users.admin_router import router as admin_users_router
from app.modules.users.audit_router import router as audit_router
from app.modules.users.auth_router import router as auth_router
from app.modules.users.email_router import router as email_router
from app.modules.users.family_router import router as family_router
from app.modules.users.reset_router import router as reset_router

ROUTERS = (
    health_router,
    auth_router,
    reset_router,
    email_router,
    family_router,
    admin_users_router,
    audit_router,
    catalog_router,
    teachers_router,
    students_router,
    photos_router,
    booking_router,
    requests_router,
    notifications_router,
    courses_router,
    teacher_courses_router,
    library_router,
    attachments_router,
    import_router,
    images_router,
    certificates_router,
    assessments_router,
    teacher_assessments_router,
    rewards_router,
    dashboard_router,
    ai_router,
    moderation_router,
    resources_router,
    classroom_router,
)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.engine = build_engine(settings)
        app.state.session_factory = sessionmaker(app.state.engine, expire_on_commit=False)
        yield
        app.state.engine.dispose()

    app = FastAPI(
        title="EduNova API",
        version="0.1.0",
        lifespan=lifespan,
        docs_url="/api/docs",
        redoc_url=None,
        openapi_url="/api/openapi.json",
    )
    app.state.settings = settings
    app.state.login_limiter = RateLimiter(
        settings.login_max_attempts, settings.login_window_seconds
    )
    app.state.registration_limiter = RateLimiter(settings.registrations_per_hour, 3600)
    app.state.reset_ip_limiter = RateLimiter(10, 3600)
    app.state.reset_address_limiter = RateLimiter(3, 3600)
    app.state.verification_limiter = RateLimiter(3, 3600)
    register_error_handlers(app)
    for router in ROUTERS:
        app.include_router(router, prefix="/api/v1")
    return app
