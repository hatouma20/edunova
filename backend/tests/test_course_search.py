"""Recherche de cours par mot dans le titre ou la description."""

from fastapi.testclient import TestClient

from tests.conftest import Signup
from tests.helpers import approved_teacher
from tests.test_courses import COURSE, LESSON


def publish(teacher: TestClient, **changes: str) -> None:
    course_id = teacher.post("/api/v1/teacher/courses", json={**COURSE, **changes}).json()["id"]
    url = f"/api/v1/teacher/courses/{course_id}"
    teacher.post(f"{url}/lessons", json=LESSON)
    assert teacher.post(f"{url}/publish", json={"published": True}).status_code == 200


def titles(client: TestClient, **params: str) -> list[str]:
    return [course["title"] for course in client.get("/api/v1/courses", params=params).json()]


def test_courses_are_searched_by_word_in_title_or_description(
    client: TestClient, signup: Signup, admin: TestClient
) -> None:
    teacher, _ = approved_teacher(signup, admin)
    publish(teacher, title="Les fractions", description="Découvrir les parts")
    publish(teacher, title="Les équations", description="Résoudre avec des FRACTIONS simples")
    publish(teacher, title="La géométrie", description="Triangles et cercles")

    assert sorted(titles(client, q="fraction")) == ["Les fractions", "Les équations"]
    assert titles(client, q="triangle") == ["La géométrie"]
    assert titles(client, q="  ") != []
    assert titles(client, q="zzz") == []
    assert titles(client, q="%") == []  # joker littéral
    assert titles(client, q="fraction", level="b9") == []
