"""Écriture compacte du contenu de départ."""

from typing import Any


def ltr(expression: str) -> str:
    """Isole un calcul pour qu'il se lise de gauche à droite dans un texte arabe."""
    return f"⁦{expression}⁩"


def q(prompt: str, choices: list[str], answer: int, explanation: str) -> dict[str, Any]:
    """Question de quiz d'une leçon."""
    return {"prompt": prompt, "choices": choices, "answer": answer, "explanation": explanation}


def mcq(prompt: str, choices: list[str], answer: int, explanation: str) -> dict[str, Any]:
    """QCM d'un devoir, corrigé par le code."""
    return {"type": "choice", **q(prompt, choices, answer, explanation), "points": 2}


def written(prompt: str, guidance: str, points: int = 6) -> dict[str, Any]:
    """Réponse rédigée d'un devoir ; `guidance` est le corrigé (barème pour l'enseignant)."""
    return {
        "type": "text",
        "prompt": prompt,
        "choices": [],
        "answer": None,
        "explanation": guidance,
        "points": points,
    }
