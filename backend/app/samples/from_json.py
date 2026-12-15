"""Cours écrits en JSON, plus faciles à relire et corriger.

Un cours : s (matière), l (niveau), f (filière, facultatif), g (langue), t (titre), d (description),
lessons : [titre, contenu, [question…]],
homework : [titre, consigne, [question…], [question rédigée, barème]].
Une question : [énoncé, [choix…], indice de la bonne réponse, explication].
"""

import json
from pathlib import Path
from typing import Any

from app.samples.helpers import mcq, q, written


def expand(course: dict[str, Any]) -> dict[str, Any]:
    title, instructions, choices, text = course["homework"]
    track = {"track": course["f"]} if "f" in course else {}
    return {
        "subject": course["s"],
        "level": course["l"],
        **track,
        "language": course["g"],
        "title": course["t"],
        "description": course["d"],
        "lessons": [
            {"title": name, "content": content, "questions": [q(*item) for item in questions]}
            for name, content, questions in course["lessons"]
        ],
        "homework": {
            "title": title,
            "instructions": instructions,
            "questions": [mcq(*item) for item in choices] + [written(*text)],
        },
    }


def read(name: str) -> list[dict[str, Any]]:
    path = Path(__file__).with_name(name)
    return [expand(course) for course in json.loads(path.read_text(encoding="utf-8"))]
