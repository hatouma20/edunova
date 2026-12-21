from typing import Any

from fastapi import APIRouter

from app.core.errors import ApiError
from app.modules.catalog.data import CATALOG, CODES, LEVEL_TRACKS, PROGRAM, SUBJECTS, TRACK_PROGRAM
from app.samples import SAMPLES

router = APIRouter(prefix="/catalog", tags=["catalog"])


@router.get("")
def catalog() -> dict[str, Any]:
    # `level_tracks` : les filières de chaque niveau, pour les listes déroulantes.
    return {**CATALOG, "level_tracks": LEVEL_TRACKS}


@router.get("/levels/{code}")
def level_program(code: str, track: str | None = None) -> dict[str, Any]:
    """Programme d'un niveau (ou d'une de ses filières) : matières et plan des cours préparés.

    Seuls les titres sont publics : leçons et corrigés attendent la relecture d'un enseignant.
    """
    if code not in CODES["levels"]:
        raise ApiError(404, "not_found", "Level not found")
    tracks = LEVEL_TRACKS.get(code, [])
    if track is not None and track not in tracks:
        raise ApiError(404, "not_found", "Track not found")
    outlines: dict[str, list[dict[str, Any]]] = {}
    for sample in SAMPLES:
        # Le tronc commun laisse de côté les cours d'une filière ; une filière y ajoute les siens.
        if (
            sample["level"] == code
            and sample["subject"] in CODES["subjects"]
            and sample.get("track") in (None, track)
        ):
            outlines.setdefault(sample["subject"], []).append(
                {
                    "title": sample["title"],
                    "language": sample["language"],
                    "lessons": [lesson["title"] for lesson in sample["lessons"]],
                }
            )
    if track is not None:
        # Une filière : ses matières seulement, dans son ordre.
        subjects = TRACK_PROGRAM[track]
    else:
        # Le tronc commun d'abord, puis les options pour lesquelles un cours existe.
        wanted = set(PROGRAM.get(code, [])) | set(outlines)
        order = PROGRAM.get(code, []) + [item["code"] for item in SUBJECTS]
        subjects = sorted(wanted, key=order.index)
    return {
        "tracks": tracks,
        "subjects": [{"code": s, "outline": outlines.get(s, [])} for s in subjects],
    }
