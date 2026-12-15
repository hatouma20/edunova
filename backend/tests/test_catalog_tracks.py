from fastapi.testclient import TestClient

from app.modules.catalog.data import CODES, LEVEL_TRACKS, TRACK_PROGRAM

API = "/api/v1/catalog"


def test_every_track_belongs_to_a_level_and_uses_known_subjects() -> None:
    assert set(LEVEL_TRACKS) <= CODES["levels"]
    used = {track for tracks in LEVEL_TRACKS.values() for track in tracks}
    assert used == CODES["tracks"] == set(TRACK_PROGRAM)
    for subjects in TRACK_PROGRAM.values():
        assert set(subjects) <= CODES["subjects"]
        assert len(subjects) == len(set(subjects))


def test_the_catalog_lists_tracks_in_three_languages(client: TestClient) -> None:
    tracks = client.get(API).json()["tracks"]

    assert {t["code"] for t in tracks} == CODES["tracks"]
    assert all(t["ar"] and t["fr"] and t["en"] for t in tracks)
    assert client.get(API).json()["level_tracks"] == LEVEL_TRACKS


def test_a_level_page_says_which_tracks_it_has(client: TestClient) -> None:
    assert client.get(f"{API}/levels/s3").json()["tracks"] == LEVEL_TRACKS["s3"]
    assert len(LEVEL_TRACKS["s2"]) == 4 and len(LEVEL_TRACKS["s4"]) == 6
    assert client.get(f"{API}/levels/b9").json()["tracks"] == []


def test_a_track_page_has_its_own_subjects(client: TestClient) -> None:
    letters = client.get(f"{API}/levels/s3?track=letters").json()["subjects"]
    technical = client.get(f"{API}/levels/s3?track=technical").json()["subjects"]

    letters_codes = [s["code"] for s in letters]
    assert letters_codes == TRACK_PROGRAM["letters"]
    assert "philosophy" in letters_codes and "life_sciences" not in letters_codes
    assert "technology" in [s["code"] for s in technical]


def test_unknown_track_or_a_level_without_tracks_is_404(client: TestClient) -> None:
    assert client.get(f"{API}/levels/s3?track=nope").status_code == 404
    assert client.get(f"{API}/levels/s3?track=it_tech").status_code == 404  # propre à la 2e
    assert client.get(f"{API}/levels/b9?track=letters").status_code == 404
