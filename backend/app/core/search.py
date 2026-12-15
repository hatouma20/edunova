"""Recherche « contient » : % et _ saisis par l'utilisateur sont cherchés tels quels."""

ESCAPE = "\\"


def contains(text: str) -> str:
    escaped = (
        text.strip()
        .replace(ESCAPE, ESCAPE * 2)
        .replace("%", ESCAPE + "%")
        .replace("_", ESCAPE + "_")
    )
    return f"%{escaped}%"
