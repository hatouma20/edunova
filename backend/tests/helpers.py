from datetime import UTC, date, datetime, timedelta

from fastapi.testclient import TestClient

from tests.conftest import PASSWORD, Signup

PROFILE: dict[str, object] = {
    "headline": "Professeur de mathématiques",
    "bio": "J'accompagne les élèves du collège.",
    "diplomas": "Licence de mathématiques",
    "experience_years": 6,
    "subjects": ["math"],
    "levels": ["b7", "b8", "b9"],
    "languages": ["ar", "fr"],
    "price_millimes": 30_000,
    "mode": "both",
    "governorate": "sfax",
    "video_url": None,
}


def approved_teacher(
    signup: Signup, admin: TestClient, email: str = "teacher@example.com"
) -> tuple[TestClient, str]:
    teacher = signup("teacher", email)
    teacher_id = teacher.put("/api/v1/teacher/profile", json=PROFILE).json()["id"]
    url = f"/api/v1/admin/teachers/{teacher_id}/review"
    assert admin.post(url, json={"approve": True}).status_code == 200
    return teacher, teacher_id


def slot_payload(hours_from_now: int = 48, capacity: int = 1) -> dict[str, object]:
    start = datetime.now(UTC).replace(microsecond=0) + timedelta(hours=hours_from_now)
    return {
        "starts_at": start.isoformat(),
        "ends_at": (start + timedelta(hours=1)).isoformat(),
        "capacity": capacity,
        "mode": "online",
    }


def child_of(parent: TestClient, username: str = "yassine") -> str:
    birth = (date.today() - timedelta(days=12 * 365)).isoformat()
    body = {
        "full_name": username,
        "username": username,
        "password": PASSWORD,
        "birth_date": birth,
    }
    return str(parent.post("/api/v1/family/children", json=body).json()["id"])
