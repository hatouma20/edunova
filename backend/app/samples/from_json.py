"""Cours écrits en JSON, plus faciles à relire et corriger.

Un cours : s (matière), l (niveau), f (filière, facultatif), g (langue), t (titre), d (description),
lessons : [titre, contenu, [question…]],
homework : [titre, consigne, [question…], [question rédigée, barème]],
exam (facultatif) : [titre, consigne, minutes, [question…], [[question rédigée, barème]…]].
Une question : [énoncé, [choix…], indice de la bonne réponse, explication].
"""

import json
import random
from pathlib import Path
from typing import Any

from app.samples.helpers import mcq, q, written


def mixed(item: list[Any]) -> list[Any]:
    """Place la bonne réponse à un rang imprévisible, toujours le même pour une même question.

    Les cours sont écrits avec la bonne réponse en premier : sans ce mélange, il suffirait de
    toujours cocher le premier choix. Le tirage dépend de l'énoncé, donc il est stable d'un
    chargement à l'autre.
    """
    prompt, choices, answer, explanation = item
    order = list(range(len(choices)))
    random.Random(prompt).shuffle(order)  # noqa: S311 (ordre d'affichage, rien de secret)
    return [prompt, [choices[i] for i in order], order.index(answer), explanation]


def expand(course: dict[str, Any]) -> dict[str, Any]:
    title, instructions, choices, text = course["homework"]
    exam: dict[str, Any] = {}
    if "exam" in course:
        exam_title, exam_instructions, minutes, exam_choices, exam_texts = course["exam"]
        exam = {
            "exam": {
                "title": exam_title,
                "instructions": exam_instructions,
                "duration_minutes": minutes,
                "questions": [mcq(*mixed(item)) for item in exam_choices] + [written(*item) for item in exam_texts],
            }
        }
    track = {"track": course["f"]} if "f" in course else {}
    return {
        "subject": course["s"],
        "level": course["l"],
        **track,
        "language": course["g"],
        "title": course["t"],
        "description": course["d"],
        "lessons": [
            {
                "title": name,
                "content": content,
                "questions": [q(*mixed(item)) for item in questions],
            }
            for name, content, questions in course["lessons"]
        ],
        "homework": {
            "title": title,
            "instructions": instructions,
            "questions": [mcq(*mixed(item)) for item in choices] + [written(*text)],
        },
        **exam,
    }


def read(name: str) -> list[dict[str, Any]]:
    path = Path(__file__).with_name(name)
    return [expand(course) for course in json.loads(path.read_text(encoding="utf-8"))]
