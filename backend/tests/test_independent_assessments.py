"""Séries d'exercices et examens écrits sans cours : visés par matière, niveau et section."""

from fastapi.testclient import TestClient

from tests.conftest import Signup
from tests.helpers import approved_teacher, child_of
from tests.test_assessments import OPEN, payload
from tests.test_courses import COURSE, LESSON, published_course

NEW = "/api/v1/teacher/assessments"
TARGET = {"subject": "math", "level": "b7"}
ANSWERS = {"answers": ["x"]}


def series(teacher: TestClient, **changes: object) -> dict[str, object]:
    body = {**payload("homework", questions=[OPEN]), **TARGET, **changes}
    created = teacher.post(NEW, json=body)
    assert created.status_code == 201, created.text
    out: dict[str, object] = created.json()
    return out


def publish(teacher: TestClient, work: dict[str, object]) -> None:
    url = f"{NEW}/{work['id']}/publish"
    assert teacher.post(url, json={"published": True}).is_success


def test_a_series_is_written_without_a_course(signup: Signup, admin: TestClient) -> None:
    teacher, _ = approved_teacher(signup, admin)
    work = series(teacher)

    assert work["course_id"] is None
    assert (work["subject"], work["level"], work["track"]) == ("math", "b7", None)
    listed = teacher.get(NEW).json()
    assert [item["id"] for item in listed] == [work["id"]]
    assert listed[0]["course_title"] == "" and listed[0]["level"] == "b7"
    # Modifiable comme les autres travaux.
    changed = teacher.put(f"{NEW}/{work['id']}", json=payload("homework", title="Autre titre"))
    assert changed.json()["title"] == "Autre titre"


def test_the_target_must_exist_in_the_catalog(signup: Signup, admin: TestClient) -> None:
    teacher, _ = approved_teacher(signup, admin)
    base = payload("exam")
    unknown = teacher.post(NEW, json={**base, "subject": "math", "level": "zz"})
    wrong_track = teacher.post(
        NEW, json={**base, "subject": "math", "level": "b7", "track": "experimental"}
    )
    missing = teacher.post(NEW, json=base)

    assert unknown.status_code == wrong_track.status_code == missing.status_code == 422
    ok = teacher.post(NEW, json={**base, "subject": "math", "level": "s3", "track": "experimental"})
    assert ok.status_code == 201 and ok.json()["track"] == "experimental"


def test_students_of_the_matching_level_see_it_and_others_do_not(
    signup: Signup, admin: TestClient
) -> None:
    teacher, _ = approved_teacher(signup, admin)
    course_id, _ = published_course(teacher)  # mathématiques, niveau b7
    other_id = teacher.post("/api/v1/teacher/courses", json={**COURSE, "level": "b8"}).json()["id"]
    teacher.post(f"/api/v1/teacher/courses/{other_id}/lessons", json=LESSON)
    inside = signup("student", "dedans@example.com")
    inside.post(f"/api/v1/courses/{course_id}/enroll", json={})
    outside = signup("student", "dehors@example.com")
    work = series(teacher)
    publish(teacher, work)

    seen = inside.get("/api/v1/my/assessments").json()
    assert [(row["id"], row["course_title"], row["level"]) for row in seen] == [
        (work["id"], "", "b7")
    ]
    assert outside.get("/api/v1/my/assessments").json() == []
    assert inside.get(f"/api/v1/assessments/{work['id']}").status_code == 200
    assert outside.get(f"/api/v1/assessments/{work['id']}").status_code == 404


def test_the_student_takes_it_and_the_teacher_grades_it(signup: Signup, admin: TestClient) -> None:
    teacher, _ = approved_teacher(signup, admin)
    course_id, _ = published_course(teacher)
    student = signup("student")
    student.post(f"/api/v1/courses/{course_id}/enroll", json={})
    work = series(teacher)
    publish(teacher, work)
    url = f"/api/v1/assessments/{work['id']}"

    sheet = student.get(url).json()
    assert sheet["course_id"] is None
    assert student.put(f"{url}/answers", json=ANSWERS).status_code == 204
    assert student.post(f"{url}/submit", json=ANSWERS).json()["status"] == "submitted"
    to_do = teacher.get(NEW).json()[0]
    assert to_do["copies"] == 1 and to_do["to_grade"] == 1
    me = teacher.get(f"{NEW}/{work['id']}/submissions").json()[0]["student_id"]
    graded = teacher.post(f"{NEW}/{work['id']}/submissions/{me}/grade", json={"points": {"0": 3}})
    assert graded.json()["mark"] == 20.0
    assert student.get("/api/v1/my/assessments").json()[0]["mark"] == 20.0


def test_two_matching_courses_give_one_line_per_student(signup: Signup, admin: TestClient) -> None:
    teacher, _ = approved_teacher(signup, admin)
    first, _ = published_course(teacher)
    second, _ = published_course(teacher)
    student = signup("student")
    student.post(f"/api/v1/courses/{first}/enroll", json={})
    student.post(f"/api/v1/courses/{second}/enroll", json={})
    publish(teacher, series(teacher))

    assert len(student.get("/api/v1/my/assessments").json()) == 1


def test_the_section_narrows_the_audience(signup: Signup, admin: TestClient) -> None:
    teacher, _ = approved_teacher(signup, admin)
    course = {**COURSE, "level": "s3", "track": "experimental"}
    course_id = teacher.post("/api/v1/teacher/courses", json=course).json()["id"]
    url = f"/api/v1/teacher/courses/{course_id}"
    teacher.post(f"{url}/lessons", json=LESSON)
    assert teacher.post(f"{url}/publish", json={"published": True}).status_code == 200
    student = signup("student")
    student.post(f"/api/v1/courses/{course_id}/enroll", json={})
    mine = series(teacher, level="s3", track="experimental")
    elsewhere = series(teacher, level="s3", track="economy", title="Autre section")
    publish(teacher, mine)
    publish(teacher, elsewhere)

    assert [row["id"] for row in student.get("/api/v1/my/assessments").json()] == [mine["id"]]


def test_a_parent_follows_the_series_of_the_child(signup: Signup, admin: TestClient) -> None:
    teacher, _ = approved_teacher(signup, admin)
    course_id, _ = published_course(teacher)
    parent = signup("parent")
    child = child_of(parent)
    assert parent.post(f"/api/v1/courses/{course_id}/enroll", json={"student_id": child}).is_success
    publish(teacher, series(teacher))

    rows = parent.get("/api/v1/my/assessments").json()
    assert len(rows) == 1 and rows[0]["student_id"] == child


def test_only_the_owner_manages_it(signup: Signup, admin: TestClient) -> None:
    teacher, _ = approved_teacher(signup, admin)
    rival, _ = approved_teacher(signup, admin, "rival@example.com")
    work = series(teacher)
    url = f"{NEW}/{work['id']}"

    assert rival.get(url).status_code == 404
    assert rival.put(url, json=payload("homework")).status_code == 404
    assert rival.delete(f"{url}?confirm=true").status_code == 404
    assert rival.get(NEW).json() == []
    assert teacher.delete(f"{url}?confirm=true").status_code == 204


def test_a_draft_stays_private(signup: Signup, admin: TestClient) -> None:
    teacher, _ = approved_teacher(signup, admin)
    course_id, _ = published_course(teacher)
    student = signup("student")
    student.post(f"/api/v1/courses/{course_id}/enroll", json={})
    work = series(teacher)

    assert student.get("/api/v1/my/assessments").json() == []
    assert student.get(f"/api/v1/assessments/{work['id']}").status_code == 404
