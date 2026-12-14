from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app

UNREACHABLE_DB = "postgresql+psycopg://edunova:x@127.0.0.1:1/edunova"


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(create_app()) as test_client:
        yield test_client


@pytest.fixture
def client_without_db() -> Iterator[TestClient]:
    with TestClient(create_app(Settings(database_url=UNREACHABLE_DB))) as test_client:
        yield test_client


def test_live_answers_even_when_database_is_down(client_without_db: TestClient) -> None:
    response = client_without_db.get("/api/v1/health/live")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ready_reports_unavailable_database(client_without_db: TestClient) -> None:
    response = client_without_db.get("/api/v1/health/ready")

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "database_unavailable"


def test_unknown_route_uses_common_error_format(client_without_db: TestClient) -> None:
    response = client_without_db.get("/api/v1/nope")

    assert response.status_code == 404
    assert response.json() == {"error": {"code": "not_found", "message": "Not Found"}}


@pytest.mark.integration
def test_ready_reports_reachable_database(client: TestClient) -> None:
    response = client.get("/api/v1/health/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}
