from fastapi.testclient import TestClient

from tests.conftest import Signup
from tests.helpers import approved_teacher
from tests.test_courses import COURSE, LESSON

TEACHER = "/api/v1/teacher/courses"


def course(level: str, track: str | None = None) -> dict[str, object]:
    return {**COURSE, "level": level, "track": track}


def publish(teacher: TestClient, body: dict[str, object]) -> str:
    created = teacher.post(TEACHER, json=body)
    assert created.status_code == 201, created.text
    course_id = created.json()["id"]
    teacher.post(f"{TEACHER}/{course_id}/lessons", json=LESSON)
    assert teacher.post(f"{TEACHER}/{course_id}/publish", json={"published": True}).is_success
    return str(course_id)


def test_a_course_may_belong_to_a_track_of_its_level(signup: Signup, admin: TestClient) -> None:
    teacher, _ = approved_teacher(signup, admin)

    created = teacher.post(TEACHER, json=course("s3", "letters"))
    plain = teacher.post(TEACHER, json=COURSE)

    assert created.status_code == 201 and created.json()["track"] == "letters"
    assert plain.json()["track"] is None  # toutes les filières
    changed = teacher.put(f"{TEACHER}/{created.json()['id']}", json=course("s3", "technical"))
    assert changed.json()["track"] == "technical"


def test_a_track_must_exist_at_that_level(signup: Signup, admin: TestClient) -> None:
    teacher, _ = approved_teacher(signup, admin)

    for level, track in (("s2", "mathematics"), ("s3", "it_tech"), ("b7", "letters"), ("s3", "x")):
        assert teacher.post(TEACHER, json=course(level, track)).status_code == 422, (level, track)
    mine = teacher.post(TEACHER, json=course("s3", "letters")).json()["id"]
    assert teacher.put(f"{TEACHER}/{mine}", json=course("b9", "letters")).status_code == 422


def test_a_track_view_shows_common_courses_and_its_own_only(
    signup: Signup, admin: TestClient, client: TestClient
) -> None:
    teacher, _ = approved_teacher(signup, admin)
    common = publish(teacher, course("s3"))
    letters = publish(teacher, course("s3", "letters"))
    technical = publish(teacher, course("s3", "technical"))

    def ids(query: str) -> set[str]:
        return {c["id"] for c in client.get(f"/api/v1/courses?{query}").json()}

    assert ids("level=s3&track=letters") == {common, letters}
    assert ids("level=s3&track=technical") == {common, technical}
    assert ids("level=s3") == {common, letters, technical}
