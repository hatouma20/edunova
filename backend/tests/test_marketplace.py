from fastapi.testclient import TestClient

from tests.conftest import Signup
from tests.helpers import PROFILE, approved_teacher


def test_catalog_describes_the_tunisian_school_system(client: TestClient) -> None:
    catalog = client.get("/api/v1/catalog").json()

    assert len(catalog["governorates"]) == 24
    assert {"b1", "b9", "s4"} <= {level["code"] for level in catalog["levels"]}
    for name, group in catalog.items():
        if name == "level_tracks":  # correspondance niveau -> filières, pas une liste de libellés
            continue
        assert all({"code", "ar", "fr", "en"} <= item.keys() for item in group)


def test_a_new_profile_is_hidden_until_an_administrator_approves_it(
    client: TestClient, signup: Signup, admin: TestClient
) -> None:
    teacher = signup("teacher")

    saved = teacher.put("/api/v1/teacher/profile", json=PROFILE)

    assert saved.json()["status"] == "pending"
    assert client.get("/api/v1/teachers").json()["total"] == 0
    teacher_id = saved.json()["id"]
    assert client.get(f"/api/v1/teachers/{teacher_id}").status_code == 404
    admin.post(f"/api/v1/admin/teachers/{teacher_id}/review", json={"approve": True})
    assert client.get("/api/v1/teachers").json()["items"][0]["id"] == teacher_id
    assert "email" not in client.get(f"/api/v1/teachers/{teacher_id}").text


def test_search_filters_the_approved_teachers(
    client: TestClient, signup: Signup, admin: TestClient
) -> None:
    approved_teacher(signup, admin)

    def total(**params: object) -> int:
        return client.get("/api/v1/teachers", params=params).json()["total"]

    assert total(subject="math", level="b9", language="ar", governorate="sfax") == 1
    assert total(subject="arabic") == 0
    assert total(level="s4") == 0
    assert total(max_price_millimes=20_000) == 0
    assert total(mode="online") == 1


def test_editing_the_presentation_requires_a_new_review(signup: Signup, admin: TestClient) -> None:
    teacher, _ = approved_teacher(signup, admin)

    price = teacher.put("/api/v1/teacher/profile", json={**PROFILE, "price_millimes": 40_000})
    text = teacher.put("/api/v1/teacher/profile", json={**PROFILE, "bio": "Nouveau texte"})

    assert price.json()["status"] == "approved"
    assert text.json()["status"] == "pending"


def test_profile_rejects_unknown_codes(signup: Signup) -> None:
    response = signup("teacher").put(
        "/api/v1/teacher/profile", json={**PROFILE, "subjects": ["magie"]}
    )

    assert response.status_code == 422


def test_only_administrators_review_profiles(signup: Signup) -> None:
    teacher = signup("teacher")
    teacher_id = teacher.put("/api/v1/teacher/profile", json=PROFILE).json()["id"]

    response = teacher.post(f"/api/v1/admin/teachers/{teacher_id}/review", json={"approve": True})

    assert response.status_code == 403
