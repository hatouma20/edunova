"""Les tests tournent sur une base `<nom>_test`, jamais sur les données."""

import os
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, make_url, text

# Les tests couvrent tout le référentiel, quel que soit le périmètre ouvert par l'environnement.
os.environ["CATALOG_LEVELS"] = ""
os.environ["CATALOG_SUBJECTS"] = ""

from app.core import mail  # noqa: E402
from app.core.config import Settings  # noqa: E402
from app.core.db import Base  # noqa: E402
from app.main import create_app  # noqa: E402

PASSWORD = "Tr3s-long-secret"
ROOT = Path(__file__).resolve().parents[1]
MAIL = {
    "smtp_host": "smtp.example.com",
    "smtp_from": "EduNova <no-reply@edunova.example>",
    "public_url": "https://edunova.example/",
}


@pytest.fixture(scope="session")
def test_database_url() -> str:
    url = make_url(Settings().database_url)
    test_url = url.set(database=f"{url.database}_test")
    server = create_engine(url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with server.connect() as connection:
        exists = connection.execute(
            text("SELECT 1 FROM pg_database WHERE datname = :name"), {"name": test_url.database}
        ).scalar()
        if not exists:
            connection.execute(text(f'CREATE DATABASE "{test_url.database}"'))
    server.dispose()
    rendered = test_url.render_as_string(hide_password=False)
    config = Config(str(ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(ROOT / "migrations"))
    config.attributes["database_url"] = rendered
    command.upgrade(config, "head")
    command.downgrade(config, "base")  # les migrations doivent être réversibles
    command.upgrade(config, "head")
    command.check(config)  # les modèles et les migrations concordent
    return rendered


@pytest.fixture
def app(test_database_url: str) -> Iterator[FastAPI]:
    assert test_database_url.endswith("_test")
    engine = create_engine(test_database_url)
    tables = ", ".join(table.name for table in Base.metadata.sorted_tables)
    if tables:
        with engine.begin() as connection:
            connection.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))
    engine.dispose()
    application = create_app(Settings(database_url=test_database_url, cookie_secure=False))
    with TestClient(application):
        yield application


@pytest.fixture
def client(app: FastAPI) -> TestClient:
    return TestClient(app)


@pytest.fixture
def outbox(app: FastAPI, monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, str, str]]:
    """Active l'envoi d'e-mails et retient les messages : (destinataire, sujet, texte)."""
    app.state.settings = app.state.settings.model_copy(update=MAIL)
    sent: list[tuple[str, str, str]] = []
    monkeypatch.setattr(mail, "send", lambda _settings, *message: sent.append(message))
    return sent


Signup = Callable[..., TestClient]


@pytest.fixture
def signup(app: FastAPI) -> Signup:
    """Inscrit un utilisateur et renvoie son client, connecté et muni du jeton CSRF."""

    def _signup(role: str, email: str | None = None, **extra: object) -> TestClient:
        user_client = TestClient(app)
        payload: dict[str, object] = {
            "role": role,
            "full_name": f"Test {role}",
            "email": email or f"{role}@example.com",
            "password": PASSWORD,
            **extra,
        }
        if role == "student":
            payload.setdefault("birth_date", "2000-01-01")
        response = user_client.post("/api/v1/auth/register", json=payload)
        assert response.status_code == 201, response.text
        user_client.headers["X-CSRF-Token"] = response.json()["csrf_token"]
        return user_client

    return _signup


@pytest.fixture
def admin(app: FastAPI) -> TestClient:
    from app.modules.users.service import create_admin

    with app.state.session_factory() as db:
        create_admin(db, "admin@example.com", PASSWORD, "Admin")
    admin_client = TestClient(app)
    response = admin_client.post(
        "/api/v1/auth/login", json={"identifier": "admin@example.com", "password": PASSWORD}
    )
    assert response.status_code == 200, response.text
    admin_client.headers["X-CSRF-Token"] = response.json()["csrf_token"]
    return admin_client
