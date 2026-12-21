"""La plateforme peut n'ouvrir que certains niveaux et matières (variables d'environnement)."""

import json
import os
import subprocess
import sys

import pytest
from fastapi.testclient import TestClient

from app.modules.catalog.data import CODES
from tests.conftest import Signup
from tests.helpers import approved_teacher

CODE = (
    "import json;"
    "from app.modules.catalog import data;"
    "print(json.dumps({"
    "'levels':[l['code'] for l in data.CATALOG['levels']],"
    "'subjects':[s['code'] for s in data.CATALOG['subjects']],"
    "'tracks':[t['code'] for t in data.CATALOG['tracks']],"
    "'level_tracks':data.LEVEL_TRACKS,"
    "'program':data.PROGRAM}))"
)


def catalog(**scope: str) -> dict[str, object]:
    env = {**os.environ, "CATALOG_LEVELS": "", "CATALOG_SUBJECTS": "", **scope}
    out = subprocess.run(  # noqa: S603
        [sys.executable, "-c", CODE], env=env, capture_output=True, text=True, check=True
    )
    parsed: dict[str, object] = json.loads(out.stdout)
    return parsed


def test_the_whole_curriculum_is_open_by_default() -> None:
    full = catalog()
    assert len(full["levels"]) == 13 and "arabic" in full["subjects"]  # type: ignore[arg-type]
    assert catalog(CATALOG_LEVELS="all", CATALOG_SUBJECTS="all") == full


def test_a_platform_can_open_only_some_levels_and_subjects() -> None:
    narrow = catalog(CATALOG_LEVELS="b1, b2,b3", CATALOG_SUBJECTS="math")

    assert narrow["levels"] == ["b1", "b2", "b3"]
    assert narrow["subjects"] == ["math"]
    assert narrow["tracks"] == [] and narrow["level_tracks"] == {}
    assert narrow["program"] == {}  # le tronc commun ne commence qu'au collège


def test_a_platform_can_close_some_levels_and_keep_the_others() -> None:
    full = catalog()
    closed = catalog(CATALOG_LEVELS="-b1,-b2,-b3,-b4,-b5,-b6", CATALOG_SUBJECTS="math")

    assert closed["levels"] == [
        code for code in full["levels"] if code not in {"b1", "b2", "b3", "b4", "b5", "b6"}
    ]  # type: ignore[union-attr]
    assert closed["levels"][:3] == ["b7", "b8", "b9"]  # type: ignore[index]
    assert closed["subjects"] == ["math"]
    assert closed["tracks"] == full["tracks"]  # les sections du lycée restent ouvertes


def test_sections_stay_with_the_levels_that_have_them() -> None:
    narrow = catalog(CATALOG_LEVELS="s3", CATALOG_SUBJECTS="math,physics")

    assert narrow["levels"] == ["s3"]
    assert set(narrow["subjects"]) == {"math", "physics"}  # type: ignore[arg-type]
    assert "mathematics" in narrow["tracks"]  # type: ignore[operator]
    assert set(narrow["level_tracks"]) == {"s3"}  # type: ignore[arg-type]


def test_the_library_and_levels_only_offer_what_is_open(
    monkeypatch: pytest.MonkeyPatch, signup: Signup, admin: TestClient
) -> None:
    teacher, _ = approved_teacher(signup, admin)
    before = teacher.get("/api/v1/teacher/library").json()
    assert before and any(row["level"] == "b7" for row in before)
    title = next(row["title"] for row in before if row["level"] == "b7")

    monkeypatch.setitem(CODES, "levels", {"b1", "b2"})
    monkeypatch.setitem(CODES, "subjects", {"math"})

    after = teacher.get("/api/v1/teacher/library").json()
    assert after and {(row["level"], row["subject"]) for row in after} <= {
        ("b1", "math"),
        ("b2", "math"),
    }
    assert teacher.post("/api/v1/teacher/library", json={"title": title}).status_code == 404
    assert teacher.get("/api/v1/catalog/levels/b7").status_code == 404
