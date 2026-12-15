"""Cours de départ propres à une filière."""

from collections import Counter

from fastapi.testclient import TestClient

from app.modules.catalog.data import LEVEL_TRACKS, TRACK_PROGRAM
from app.samples import SAMPLES
from tests.conftest import Signup
from tests.test_courses import approved_teacher

TRACK_SAMPLES = [sample for sample in SAMPLES if sample.get("track")]
API = "/api/v1"


def test_every_track_of_every_level_has_two_starter_courses() -> None:
    offered = Counter((sample["level"], sample["track"]) for sample in TRACK_SAMPLES)
    wanted = {(level, track) for level, tracks in LEVEL_TRACKS.items() for track in tracks}
    assert set(offered) == wanted
    assert min(offered.values()) >= 2, offered
    for sample in TRACK_SAMPLES:
        assert sample["subject"] in TRACK_PROGRAM[sample["track"]], sample["title"]


def test_the_common_level_page_leaves_track_courses_out(client: TestClient) -> None:
    subjects = client.get(f"{API}/catalog/levels/s4").json()["subjects"]

    titles = {c["title"] for s in subjects for c in s["outline"]}
    assert titles.isdisjoint(sample["title"] for sample in TRACK_SAMPLES)


def test_a_track_page_shows_common_courses_and_its_own(client: TestClient) -> None:
    mine = next(s for s in TRACK_SAMPLES if s["track"] == "mathematics")
    other = next(s for s in TRACK_SAMPLES if s["track"] == "letters")
    common = next(
        s
        for s in SAMPLES
        if s["level"] == "s4" and s["subject"] == "english" and not s.get("track")
    )

    subjects = client.get(f"{API}/catalog/levels/s4?track=mathematics").json()["subjects"]

    titles = {c["title"] for s in subjects for c in s["outline"]}
    assert mine["title"] in titles and common["title"] in titles
    assert other["title"] not in titles


def test_a_teacher_copies_a_track_course_with_its_track(signup: Signup, admin: TestClient) -> None:
    teacher, _ = approved_teacher(signup, admin)
    sample = TRACK_SAMPLES[0]

    offered = {item["title"]: item for item in teacher.get(f"{API}/teacher/library").json()}
    teacher.post(f"{API}/teacher/library", json={"title": sample["title"]})

    assert offered[sample["title"]]["track"] == sample["track"]
    [course] = teacher.get(f"{API}/teacher/courses").json()
    assert course["track"] == sample["track"]
