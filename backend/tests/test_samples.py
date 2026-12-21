"""Le contenu de départ respecte les mêmes règles que la saisie d'un enseignant."""

import re
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.modules.assessments.schemas import AssessmentIn
from app.modules.catalog.data import CODES, PROGRAM
from app.modules.courses.schemas import CourseIn, LessonIn
from app.modules.users.models import User
from app.samples import SAMPLES, load_samples
from app.samples.from_json import mixed
from tests.conftest import Signup
from tests.test_courses import approved_teacher


def test_there_is_a_starter_course_for_every_school_level() -> None:
    assert {sample["level"] for sample in SAMPLES} == CODES["levels"]


def test_every_subject_is_covered_and_every_level_has_five() -> None:
    assert {sample["subject"] for sample in SAMPLES} == CODES["subjects"]
    for level in CODES["levels"]:
        subjects = {sample["subject"] for sample in SAMPLES if sample["level"] == level}
        assert len(subjects) >= 5, level


def test_each_program_subject_from_seventh_year_to_baccalaureate_has_a_course() -> None:
    covered = {(sample["level"], sample["subject"]) for sample in SAMPLES}
    wanted = {(level, subject) for level, subjects in PROGRAM.items() for subject in subjects}

    assert set(PROGRAM) == {"b7", "b8", "b9", "s1", "s2", "s3", "s4"}
    assert sorted(wanted - covered) == []


def test_a_level_page_lists_its_program_without_revealing_the_lessons(client: TestClient) -> None:
    subjects = client.get("/api/v1/catalog/levels/s4").json()["subjects"]

    codes = [subject["code"] for subject in subjects]
    assert codes[:3] == ["arabic", "french", "english"]
    assert set(PROGRAM["s4"]) <= set(codes)
    assert "spanish" in codes  # option, après le tronc commun
    course = subjects[0]["outline"][0]
    assert set(course) == {"title", "language", "lessons"}
    assert all(isinstance(title, str) for title in course["lessons"])
    assert client.get("/api/v1/catalog/levels/zz").status_code == 404


def test_every_starter_course_is_valid_content() -> None:
    due = datetime.now(UTC) + timedelta(days=7)
    titles = [sample["title"] for sample in SAMPLES]
    assert len(titles) == len(set(titles))

    for sample in SAMPLES:
        CourseIn.model_validate(sample)
        assert sample["lessons"]
        for lesson in sample["lessons"]:
            checked = LessonIn.model_validate(lesson)
            assert checked.questions
            for question in checked.questions:
                assert len(set(question.choices)) == len(question.choices), question.prompt

        homework = AssessmentIn(kind="homework", due_at=due, **sample["homework"])
        kinds = {item.type for item in homework.questions}
        assert kinds in ({"choice", "text"}, {"text"})
        # Un barème ou un corrigé accompagne chaque question.
        assert all(item.explanation for item in homework.questions)
        if kinds == {"text"}:
            check_written_series(homework.questions, minimum=4)
        if "exam" in sample:
            exam = AssessmentIn(kind="exam", due_at=due, **sample["exam"])
            assert all(item.explanation for item in exam.questions)
            if {item.type for item in exam.questions} == {"text"}:
                check_written_series(exam.questions, minimum=6)
                assert sum(item.points for item in exam.questions) == 20
            else:
                assert len(exam.questions) >= 20
                assert {item.type for item in exam.questions} == {"choice", "text"}
            for item in exam.questions:
                assert len(set(item.choices)) == len(item.choices), item.prompt


def check_written_series(items: list, minimum: int) -> None:
    """Série ou examen de type pilote : exercices rédigés, corrigé détaillé qui cite le théorème."""
    assert len(items) >= minimum
    for item in items:
        assert item.type == "text"
        assert len(item.prompt) > 120, item.prompt
        assert len(item.explanation) > 280, item.prompt
        # Le corrigé donne l'énoncé du théorème ou de la propriété utilisée.
        assert any(
            mark.lower() in item.explanation.lower()
            for mark in (
                "مبرهن",
                "الخاصي",
                "القاعد",
                "القواعد",
                "التعريف",
                "التعاريف",
                "المتطابق",
                "Théorème",
                "Propriété",
                "Formule",
                "Critère",
                "Définition",
            )
        ), item.prompt


def test_each_loaded_course_comes_with_a_draft_homework(
    app: FastAPI, signup: Signup, admin: TestClient
) -> None:
    teacher, _ = approved_teacher(signup, admin)

    with app.state.session_factory() as db:
        load_samples(db, db.scalar(select(User).where(User.email == "teacher@example.com")))

    courses = teacher.get("/api/v1/teacher/courses").json()
    samples = {sample["title"]: sample for sample in SAMPLES}
    assert len(courses) == len(SAMPLES)
    for course in courses:
        url = f"/api/v1/teacher/courses/{course['id']}/assessments"
        found = teacher.get(url).json()
        assert sorted(item["kind"] for item in found) == (
            ["exam", "homework"] if "exam" in samples[course["title"]] else ["homework"]
        )
        for item in found:
            assert item["status"] == "draft"
            assert datetime.fromisoformat(item["due_at"]) > datetime.now(UTC)


def texts(value: object) -> Iterator[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for child in value.values():
            yield from texts(child)
    elif isinstance(value, list):
        for child in value:
            yield from texts(child)


def test_arabic_content_keeps_calculations_left_to_right() -> None:
    # Sans isolation, « 5 - 3 » s'affiche inversé dans un paragraphe arabe.
    for sample in (s for s in SAMPLES if s["language"] == "ar"):
        for value in texts(sample):
            # Les appels de figure sont des paramètres techniques, non du texte lu.
            outside = re.sub(r"(?m)^!\[.*\]\(fig:.*\)$", "", value)
            outside = re.sub("⁦.*?⁩", "", outside)
            assert not re.search(r"[\d²]\s*[+\-−×÷=]\s*[(\d]|=\s*؟", outside), value
            # Un nombre signé isolé s'affiche « 3− ».
            assert not re.search(r"(?:^|[\s(])[−+]\d", outside), value


def test_mixing_keeps_the_right_answer_and_spreads_its_position() -> None:
    item = ["Combien font 2 et 2 ?", ["4", "3", "5"], 0, "somme"]
    prompt, choices, answer, _ = mixed(item)
    assert prompt == item[0] and sorted(choices) == sorted(item[1])
    assert choices[answer] == "4"
    assert mixed(item) == mixed(item)  # stable d'un chargement à l'autre
    positions = {
        sample_question["answer"]
        for sample in SAMPLES
        for lesson in sample["lessons"]
        for sample_question in lesson["questions"]
    }
    assert positions >= {0, 1, 2}


FIGURES = {
    "triangle",
    "right-triangle",
    "trig",
    "rectangle",
    "square",
    "parallelogram",
    "circle",
    "angle",
    "parallels",
    "thales",
    "numberline",
    "graph",
    "barchart",
    "symmetry",
    "plane",
    "tree",
    "histogram",
    "boxplot",
    "venn",
    "pie",
    "pythagoras",
    "shadow",
    "solid",
}


def test_every_figure_call_in_a_lesson_is_well_formed() -> None:
    """Une figure mal écrite s'afficherait comme du texte : on l'empêche dès le chargement."""
    call = re.compile(r"^!\[[^\]]*\]\(fig:([a-z-]+)(\?[^()]*)?\)$")
    found = 0
    for sample in SAMPLES:
        for lesson in sample["lessons"]:
            for line in lesson["content"].split("\n"):
                if line.lstrip().startswith("!["):
                    match = call.match(line.strip())
                    assert match and match.group(1) in FIGURES, line
                    found += 1
        # Les énoncés et corrigés de devoirs et d'examens se lisent avec le même rendu.
        for key in ("homework", "exam"):
            for item in sample.get(key, {}).get("questions", []):
                for line in (item["prompt"] + "\n" + item["explanation"]).split("\n"):
                    if line.lstrip().startswith("!["):
                        match = call.match(line.strip())
                        assert match and match.group(1) in FIGURES, line
    assert found > 20


def test_exercises_and_corrections_carry_schemas() -> None:
    """Les séries et examens de géométrie, de probabilités et de statistiques sont illustrés."""
    in_prompts = in_corrections = 0
    for sample in SAMPLES:
        for key in ("homework", "exam"):
            for item in sample.get(key, {}).get("questions", []):
                in_prompts += item["prompt"].count("](fig:")
                in_corrections += item["explanation"].count("](fig:")
    assert in_prompts >= 50
    assert in_corrections >= 50


def test_concours_courses_use_the_pedagogical_format() -> None:
    """Préparation au concours : QCM dont la correction cite la règle et explique chaque erreur."""
    concours = [s for s in SAMPLES if s["title"].startswith("مناظرة المعاهد النموذجية")]
    assert len(concours) == 4
    for sample in concours:
        assert sample["level"] == "b9" and sample["language"] == "ar"
        assert len(sample["lessons"]) == 5
        for lesson in sample["lessons"]:
            assert len(lesson["questions"]) >= 4, lesson["title"]
            for question in lesson["questions"]:
                assert "المبرهنة / القاعدة" in question["explanation"], question["prompt"]
                assert "لماذا الخيارات الأخرى خاطئة" in question["explanation"], question["prompt"]
                assert len(question["choices"]) >= 3, question["prompt"]
        assert sample["exam"]["duration_minutes"] >= 120
