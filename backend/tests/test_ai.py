"""Assistant local : brouillons de questions pour l'enseignant, jamais enregistrés seuls."""

import json
import threading
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.modules.ai import orchestrator
from tests.conftest import Signup
from tests.helpers import approved_teacher
from tests.test_courses import COURSE

GOOD = {
    "fact": "Deux moitiés font un entier.",
    "prompt": "Combien font 1/2 + 1/2 ?",
    "correct": "Un",
    "wrong": ["Deux", "Un quart"],
}
LESSON_TEXT = "Une fraction représente une partie d'un tout."


class FakeModel:
    """Un vrai serveur HTTP qui répond comme llama.cpp, avec la réponse voulue."""

    def __init__(self) -> None:
        self.reply = json.dumps({"questions": [GOOD]})
        self.requests: list[dict[str, Any]] = []
        model = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self) -> None:
                length = int(self.headers["Content-Length"])
                model.requests.append(json.loads(self.rfile.read(length)))
                body = {"choices": [{"message": {"content": model.reply}}]}
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps(body).encode())

            def log_message(self, *args: object) -> None:
                pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_port}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()


@pytest.fixture
def model(app: FastAPI) -> Iterator[FakeModel]:
    fake = FakeModel()
    app.state.settings.ai_url = fake.url
    yield fake
    fake.server.shutdown()
    fake.server.server_close()


def draft_course(teacher: TestClient) -> str:
    return str(teacher.post("/api/v1/teacher/courses", json=COURSE).json()["id"])


def ask(teacher: TestClient, course_id: str) -> Any:
    return teacher.post(
        f"/api/v1/teacher/courses/{course_id}/quiz-draft",
        json={"title": "Les fractions", "content": LESSON_TEXT},
    )


def test_the_teacher_gets_a_draft_that_is_not_saved(
    signup: Signup, admin: TestClient, model: FakeModel
) -> None:
    teacher, _ = approved_teacher(signup, admin)
    course_id = draft_course(teacher)

    response = ask(teacher, course_id)

    assert response.status_code == 200, response.text
    [question] = response.json()["questions"]
    assert question["prompt"] == GOOD["prompt"]
    assert sorted(question["choices"]) == ["Deux", "Un", "Un quart"]
    assert question["choices"][question["answer"]] == "Un"  # la bonne réponse suit le mélange
    assert question["explanation"] == GOOD["fact"]  # la phrase de la leçon sert de justification
    assert teacher.get("/api/v1/teacher/courses").json()[0]["lessons"] == []
    sent = json.dumps(model.requests[0], ensure_ascii=False)
    assert LESSON_TEXT in sent and "French" in sent


def test_unusable_output_is_dropped(signup: Signup, admin: TestClient, model: FakeModel) -> None:
    teacher, _ = approved_teacher(signup, admin)
    course_id = draft_course(teacher)
    no_answer = {**GOOD, "correct": ""}
    twice = {**GOOD, "wrong": ["un ", "Deux"]}

    model.reply = json.dumps({"questions": [no_answer, GOOD, twice, "texte"]})
    assert len(ask(teacher, course_id).json()["questions"]) == 1

    for reply in (json.dumps({"questions": [no_answer]}), "Bien sûr ! Voici", "[1, 2]"):
        model.reply = reply
        response = ask(teacher, course_id)
        assert (response.status_code, response.json()["error"]["code"]) == (502, "ai_unusable")


def test_without_a_model_the_rest_keeps_working(
    app: FastAPI, signup: Signup, admin: TestClient
) -> None:
    app.state.settings.ai_url = ""  # quel que soit l'environnement qui lance les tests
    teacher, _ = approved_teacher(signup, admin)
    course_id = draft_course(teacher)

    assert teacher.get("/api/v1/teacher/ai").json() == {"enabled": False}
    assert ask(teacher, course_id).json()["error"]["code"] == "ai_unavailable"

    app.state.settings.ai_url = "http://127.0.0.1:1"  # rien n'écoute
    response = ask(teacher, course_id)
    assert (response.status_code, response.json()["error"]["code"]) == (503, "ai_unavailable")


def test_one_generation_at_a_time(signup: Signup, admin: TestClient, model: FakeModel) -> None:
    teacher, _ = approved_teacher(signup, admin)
    course_id = draft_course(teacher)

    with orchestrator.BUSY:
        response = ask(teacher, course_id)

    assert (response.status_code, response.json()["error"]["code"]) == (429, "ai_busy")
    assert ask(teacher, course_id).status_code == 200


def test_only_the_approved_author_may_ask(
    signup: Signup, admin: TestClient, model: FakeModel
) -> None:
    teacher, _ = approved_teacher(signup, admin)
    course_id = draft_course(teacher)
    intruder, _ = approved_teacher(signup, admin, "other@example.com")
    newcomer = signup("teacher", "new@example.com")

    assert ask(intruder, course_id).status_code == 404
    assert ask(signup("student"), course_id).status_code == 403
    assert ask(newcomer, draft_course(newcomer)).json()["error"]["code"] == "profile_not_approved"
    assert model.requests == []
