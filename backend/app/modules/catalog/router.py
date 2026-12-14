from typing import Any

from fastapi import APIRouter

from app.core.errors import ApiError
from app.modules.catalog.data import CATALOG, CODES, PROGRAM, SUBJECTS
from app.samples import SAMPLES

router = APIRouter(prefix="/catalog", tags=["catalog"])


@router.get("")
def catalog() -> dict[str, list[dict[str, str]]]:
    return CATALOG


@router.get("/levels/{code}")
def level_program(code: str) -> dict[str, Any]:
    """Programme d'un niveau : matières et plan des cours préparés.

    Seuls les titres sont publics : leçons et corrigés attendent la relecture d'un enseignant.
    """
    if code not in CODES["levels"]:
        raise ApiError(404, "not_found", "Level not found")
    outlines: dict[str, list[dict[str, Any]]] = {}
    for sample in SAMPLES:
        if sample["level"] == code:
            outlines.setdefault(sample["subject"], []).append(
                {
                    "title": sample["title"],
                    "language": sample["language"],
                    "lessons": [lesson["title"] for lesson in sample["lessons"]],
                }
            )
    # Le tronc commun d'abord, puis les options pour lesquelles un cours existe.
    wanted = set(PROGRAM.get(code, [])) | set(outlines)
    order = PROGRAM.get(code, []) + [item["code"] for item in SUBJECTS]
    subjects = sorted(wanted, key=order.index)
    return {"subjects": [{"code": s, "outline": outlines.get(s, [])} for s in subjects]}
