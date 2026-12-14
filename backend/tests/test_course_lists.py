"""Aucun cours ne doit disparaître en silence quand les listes grandissent."""

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.modules.courses.models import Course
from app.modules.users.models import User
from tests.conftest import Signup
from tests.test_courses import approved_teacher


def test_catalogue_pages_and_the_teacher_sees_every_course(
    app: FastAPI, client: TestClient, signup: Signup, admin: TestClient
) -> None:
    teacher, _ = approved_teacher(signup, admin)
    with app.state.session_factory() as db:
        owner = db.scalar(select(User).where(User.email == "teacher@example.com"))
        db.add_all(
            Course(
                teacher_id=owner.id,
                title=f"Cours {number}",
                description="",
                subject="math",
                level="b7",
                language="fr",
                status="published",
            )
            for number in range(101)
        )
        db.commit()

    pages = [client.get(f"/api/v1/courses?page={page}").json() for page in range(1, 7)]

    assert [len(page) for page in pages] == [24, 24, 24, 24, 5, 0]
    assert len({course["id"] for page in pages for course in page}) == 101
    assert len(client.get("/api/v1/courses").json()) == 24
    assert client.get("/api/v1/courses?page=0").status_code == 422
    assert len(teacher.get("/api/v1/teacher/courses").json()) == 101
