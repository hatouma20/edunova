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
LESSON_TEXT = "Une fraction représente une partie d'un tout. Deux moitiés font un entier."


class FakeModel:
    """Un vrai serveur HTTP qui répond comme llama.cpp, avec la réponse voulue."""

    def __init__(self) -> None:
        self.reply = json.dumps({"questions": [GOOD]})
        self.requests: list[dict[str, Any]] = []
        model = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(b'{"status":"ok"}')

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

    assert teacher.get("/api/v1/teacher/ai").json() == {"enabled": False, "ready": False}
    assert ask(teacher, course_id).json()["error"]["code"] == "ai_unavailable"

    app.state.settings.ai_url = "http://127.0.0.1:1"  # rien n'écoute
    assert teacher.get("/api/v1/teacher/ai").json() == {"enabled": True, "ready": False}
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


def reasons(*items: dict[str, Any]) -> list[str | None]:
    lesson = orchestrator.words(LESSON_TEXT)
    return [orchestrator.judge(item, lesson) for item in items]


def test_only_questions_the_lesson_can_back_up_are_kept() -> None:
    invented = {**GOOD, "fact": "Le soleil est une étoile très chaude."}
    far_answer = {**GOOD, "correct": "Quarante-deux"}
    leaking = {**GOOD, "prompt": "Un, c'est la réponse : combien font 1/2 + 1/2 ?"}
    true_wrong = {**GOOD, "wrong": ["Deux moitiés font un entier", "Zéro"]}
    accents = {**GOOD, "fact": "DEUX MOITIES FONT UN ENTIER"}

    assert reasons(GOOD, accents) == [None, None]
    assert reasons(invented) == ["fact_not_in_lesson"]
    assert reasons(far_answer) == ["answer_not_in_fact"]
    assert reasons(leaking) == ["answer_in_question"]
    assert reasons(true_wrong) == ["wrong_choice_is_true"]
    assert reasons({**GOOD, "wrong": ["Un", "Deux"]}) == ["duplicate_choice"]
    assert reasons({"prompt": "?"}, {**GOOD, "correct": 3}) == ["malformed", "malformed"]  # type: ignore[list-item]


def test_a_wrong_choice_is_kept_when_only_a_symbol_differs_but_not_when_it_adds_to_the_answer() -> (
    None
):
    rule = {
        "fact": "Pour une baisse de t %, on multiplie par 1 − t/100.",
        "prompt": "Comment appliquer une baisse de t % ?",
        "correct": "on multiplie par 1 − t/100",
    }
    lesson = orchestrator.words(rule["fact"])
    other_sign = {**rule, "wrong": ["on multiplie par 1 + t/100", "on divise par 2"]}
    # « … + 0 » vaut la bonne réponse : une question à deux bonnes réponses est écartée.
    plus_zero = {**rule, "wrong": ["on multiplie par 1 − t/100 + 0", "on divise par 2"]}

    assert orchestrator.judge(other_sign, lesson) is None
    assert orchestrator.judge(plus_zero, lesson) == "wrong_choice_is_true"
    assert orchestrator.tokens("1 \u2212 t/100.") == ["1", "-", "t", "/", "100"]


def test_arabic_is_compared_without_short_vowels() -> None:
    lesson = orchestrator.words("الكَسْرُ يُمَثِّلُ جُزْءًا مِنَ الكُلِّ")
    fact = {
        "fact": "الكسر يمثل جزءا من الكل",
        "prompt": "ماذا يمثل الكسر؟",
        "correct": "جزءا من الكل",
        "wrong": ["الكل كله", "لا شيء"],
    }

    assert orchestrator.judge(fact, lesson) is None


def test_a_draft_is_filtered_against_the_lesson(
    signup: Signup, admin: TestClient, model: FakeModel
) -> None:
    teacher, _ = approved_teacher(signup, admin)
    course_id = draft_course(teacher)
    invented = {**GOOD, "fact": "Le soleil est une étoile très chaude."}

    model.reply = json.dumps({"questions": [invented, GOOD]})
    draft = ask(teacher, course_id).json()
    assert len(draft["questions"]) == 1
    assert draft["dropped"] == 1  # l'enseignant sait qu'une question a été écartée

    model.reply = json.dumps({"questions": [invented]})
    assert ask(teacher, course_id).json()["error"]["code"] == "ai_unusable"


HOMEWORK = {
    "choice": [GOOD],
    "open": [
        {
            "fact": "Deux moitiés font un entier.",
            "prompt": "Expliquez pourquoi deux moitiés font un entier.",
            "answer": "Deux moitiés font un entier",
        }
    ],
}


def course_with_lesson(teacher: TestClient) -> str:
    course_id = draft_course(teacher)
    lesson = {"title": "Les fractions", "content": LESSON_TEXT, "questions": []}
    assert (
        teacher.post(f"/api/v1/teacher/courses/{course_id}/lessons", json=lesson).status_code == 201
    )
    return course_id


def ask_homework(teacher: TestClient, course_id: str) -> Any:
    return teacher.post(f"/api/v1/teacher/courses/{course_id}/homework-draft")


def test_a_homework_draft_mixes_choice_and_open_questions(
    signup: Signup, admin: TestClient, model: FakeModel
) -> None:
    teacher, _ = approved_teacher(signup, admin)
    course_id = course_with_lesson(teacher)
    model.reply = json.dumps(HOMEWORK)

    response = ask_homework(teacher, course_id)

    assert response.status_code == 200, response.text
    choice, opened = response.json()["questions"]
    assert (choice["type"], choice["points"], choice["choices"][choice["answer"]]) == (
        "choice",
        2,
        "Un",
    )
    assert (opened["type"], opened["points"], opened["choices"]) == ("text", 4, [])
    assert (
        opened["explanation"] == "Deux moitiés font un entier"
    )  # corrigé à relire par l'enseignant
    assert LESSON_TEXT in json.dumps(model.requests[0], ensure_ascii=False)
    assert teacher.get(f"/api/v1/teacher/courses/{course_id}/assessments").json() == []


def test_homework_questions_not_backed_by_the_lesson_are_dropped(
    signup: Signup, admin: TestClient, model: FakeModel
) -> None:
    teacher, _ = approved_teacher(signup, admin)
    course_id = course_with_lesson(teacher)
    invented = {
        "fact": "Le soleil est une étoile très chaude.",
        "prompt": "Q ?",
        "answer": "Une étoile",
    }

    model.reply = json.dumps({"choice": [GOOD], "open": [invented]})
    draft = ask_homework(teacher, course_id).json()
    assert len(draft["questions"]) == 1
    assert draft["dropped"] == 1

    model.reply = json.dumps({"choice": [], "open": [invented]})
    assert ask_homework(teacher, course_id).json()["error"]["code"] == "ai_unusable"


def test_homework_needs_a_lesson_and_an_approved_owner(
    signup: Signup, admin: TestClient, model: FakeModel
) -> None:
    teacher, _ = approved_teacher(signup, admin)
    empty = draft_course(teacher)
    intruder, _ = approved_teacher(signup, admin, "other@example.com")
    course_id = course_with_lesson(teacher)

    assert ask_homework(teacher, empty).json()["error"]["code"] == "course_empty"
    assert ask_homework(intruder, course_id).status_code == 404
    assert ask_homework(signup("student"), course_id).status_code == 403
    assert model.requests == []


def test_the_teacher_can_tell_when_the_model_is_ready(
    signup: Signup, admin: TestClient, model: FakeModel
) -> None:
    teacher, _ = approved_teacher(signup, admin)

    assert teacher.get("/api/v1/teacher/ai").json() == {"enabled": True, "ready": True}


OUTLINE = {
    "lessons": [
        {"title": "Les fractions", "content": "Une fraction représente une partie d'un tout. " * 3},
        {
            "title": "Comparer",
            "content": "Pour comparer deux fractions, on les met au même dénominateur.",
        },
        {"title": "x", "content": "trop court"},
    ]
}


def ask_outline(teacher: TestClient, course_id: str, **body: Any) -> Any:
    payload = {
        "description": "Un cours sur les fractions pour débutants, avec des exemples.",
        **body,
    }
    return teacher.post(f"/api/v1/teacher/courses/{course_id}/outline-draft", json=payload)


def test_the_teacher_gets_a_course_outline_that_is_not_saved(
    signup: Signup, admin: TestClient, model: FakeModel
) -> None:
    teacher, _ = approved_teacher(signup, admin)
    course_id = draft_course(teacher)
    model.reply = json.dumps(OUTLINE)

    response = ask_outline(teacher, course_id, lessons=3)

    assert response.status_code == 200
    assert [lesson["title"] for lesson in response.json()["lessons"]] == [
        "Les fractions",
        "Comparer",
    ]
    assert response.json()["dropped"] == 1  # une leçon inexploitable a été écartée
    sent = model.requests[0]
    assert "3 short lessons" in sent["messages"][0]["content"]
    assert "fractions" in sent["messages"][1]["content"]
    assert teacher.get("/api/v1/teacher/courses").json()[0]["lessons"] == []


def test_the_outline_needs_a_real_description_and_a_usable_answer(
    signup: Signup, admin: TestClient, model: FakeModel
) -> None:
    teacher, _ = approved_teacher(signup, admin)
    course_id = draft_course(teacher)

    assert ask_outline(teacher, course_id, description="court").status_code == 422
    assert ask_outline(teacher, course_id, lessons=9).status_code == 422
    model.reply = json.dumps({"lessons": [OUTLINE["lessons"][2]]})
    response = ask_outline(teacher, course_id)
    assert (response.status_code, response.json()["error"]["code"]) == (502, "ai_unusable")


def test_only_the_approved_author_may_ask_for_an_outline(
    signup: Signup, admin: TestClient, model: FakeModel
) -> None:
    teacher, _ = approved_teacher(signup, admin)
    course_id = draft_course(teacher)
    intruder, _ = approved_teacher(signup, admin, "other@example.com")
    newcomer = signup("teacher", "new@example.com")

    assert ask_outline(intruder, course_id).status_code == 404
    assert ask_outline(signup("student"), course_id).status_code == 403
    assert (
        ask_outline(newcomer, draft_course(newcomer)).json()["error"]["code"]
        == "profile_not_approved"
    )
    assert model.requests == []
