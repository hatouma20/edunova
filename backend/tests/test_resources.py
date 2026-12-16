"""Niveau de l'élève et bibliothèque publique."""

import io
from datetime import date, timedelta

from fastapi.testclient import TestClient
from httpx2 import Response
from PIL import Image

from tests.conftest import PASSWORD, Signup
from tests.helpers import approved_teacher, child_of

PDF = b"%PDF-1.7\nmanuel\n%%EOF\n"
BIRTH = (date.today() - timedelta(days=20 * 365)).isoformat()


def code(response: Response) -> str:
    return response.json()["error"]["code"]


def publish(
    user: TestClient,
    title: str = "Résumé des équations",
    level: str = "b8",
    kind: str = "document",
    subject: str = "math",
) -> Response:
    return user.post(
        "/api/v1/resources/files",
        params={
            "kind": kind,
            "title": title,
            "subject": subject,
            "level": level,
            "filename": "r.pdf",
        },
        content=PDF,
        headers={"Content-Type": "application/pdf"},
    )


def real_pdf() -> bytes:
    page = Image.new("RGB", (300, 400), "white")
    out = io.BytesIO()
    page.save(out, "PDF")
    return out.getvalue()


def video(user: TestClient, title: str = "Les équations en vidéo", level: str = "b8") -> Response:
    body = {
        "title": title,
        "subject": "math",
        "level": level,
        "url": "https://videos.example/watch?v=1",
    }
    return user.post("/api/v1/resources/videos", json=body)


def student_with_level(
    signup: Signup, level: str | None, email: str = "eleve@example.com"
) -> TestClient:
    student = signup("student", email, birth_date=BIRTH)
    if level:
        assert student.patch("/api/v1/auth/me", json={"level": level}).status_code == 200
    return student


def test_a_student_picks_a_level_and_only_a_known_one(signup: Signup) -> None:
    student = signup("student", "eleve@example.com", birth_date=BIRTH)
    assert student.get("/api/v1/auth/me").json()["user"]["level"] is None
    assert student.patch("/api/v1/auth/me", json={"level": "zz"}).status_code == 422
    reply = student.patch("/api/v1/auth/me", json={"level": "b8"})
    assert reply.json()["user"]["level"] == "b8"


def test_only_students_have_a_level(signup: Signup) -> None:
    parent = signup("parent", "parent@example.com")
    assert code(parent.patch("/api/v1/auth/me", json={"level": "b8"})) == "level_for_students"


def test_a_parent_sets_the_level_of_their_own_child_only(signup: Signup) -> None:
    parent = signup("parent", "parent@example.com")
    child_id = child_of(parent)
    reply = parent.patch(f"/api/v1/family/children/{child_id}", json={"level": "b8"})
    assert reply.json()["level"] == "b8"
    other = signup("parent", "other@example.com")
    assert (
        other.patch(f"/api/v1/family/children/{child_id}", json={"level": "b9"}).status_code == 404
    )


def test_admin_and_approved_teachers_publish_and_students_see_their_level(
    signup: Signup, admin: TestClient
) -> None:
    teacher, _ = approved_teacher(signup, admin)
    assert publish(admin, "Manuel de maths", "b8", "book").status_code == 201
    assert publish(teacher, "Fiche fractions", "b8").status_code == 201
    assert video(teacher).status_code == 201
    assert publish(teacher, "Fiche bac", "s4").status_code == 201

    student = student_with_level(signup, "b8")
    page = student.get("/api/v1/resources").json()
    assert page["total"] == 3
    assert page["counts"] == {"document": 1, "book": 1, "video": 1}
    assert {item["level"] for item in page["items"]} == {"b8"}
    # Un élève qui a choisi sa classe ne peut pas parcourir une autre classe.
    assert student.get("/api/v1/resources", params={"level": "s4"}).json()["total"] == 3
    by_admin = student.get("/api/v1/resources", params={"by": "admin"}).json()
    assert [item["title"] for item in by_admin["items"]] == ["Manuel de maths"]
    assert by_admin["items"][0]["by_admin"] is True
    videos = student.get("/api/v1/resources", params={"kind": "video"}).json()
    assert videos["total"] == 1 and videos["items"][0]["url"].startswith("https://")


def test_other_roles_may_browse_any_level(signup: Signup, admin: TestClient) -> None:
    publish(admin, "Fiche bac", "s4")
    parent = signup("parent", "parent@example.com")
    assert parent.get("/api/v1/resources", params={"level": "s4"}).json()["total"] == 1
    assert parent.get("/api/v1/resources", params={"level": "b8"}).json()["total"] == 0


def test_a_pdf_is_downloaded_only_by_those_who_may_see_it(
    signup: Signup, admin: TestClient
) -> None:
    resource_id = publish(admin, "Manuel", "b8", "book").json()["id"]
    url = f"/api/v1/resources/{resource_id}/file"
    right = student_with_level(signup, "b8")
    reply = right.get(url)
    assert reply.status_code == 200 and reply.content == PDF
    assert reply.headers["content-type"] == "application/pdf"
    assert reply.headers["content-disposition"].startswith("attachment")
    # Pour la lecture dans le navigateur, le même fichier est servi « inline ».
    assert (
        right.get(url, params={"view": "true"}).headers["content-disposition"].startswith("inline")
    )
    wrong = student_with_level(signup, "b9", "autre@example.com")
    assert wrong.get(url).status_code == 404
    assert TestClient(right.app).get(url).status_code == 401


def test_videos_have_no_file(signup: Signup, admin: TestClient) -> None:
    resource_id = video(admin).json()["id"]
    assert admin.get(f"/api/v1/resources/{resource_id}/file").status_code == 404


def test_publishing_rules(signup: Signup, admin: TestClient) -> None:
    student = student_with_level(signup, "b8")
    assert publish(student).status_code == 403
    pending = signup("teacher", "pending@example.com")
    assert code(publish(pending)) == "profile_not_approved"
    teacher, _ = approved_teacher(signup, admin)
    assert publish(teacher, level="zz").status_code == 422
    assert (
        code(
            teacher.post(
                "/api/v1/resources/files",
                params={
                    "kind": "book",
                    "title": "Livre",
                    "subject": "math",
                    "level": "b8",
                    "filename": "x.pdf",
                },
                content=b"nope",
                headers={"Content-Type": "application/pdf"},
            )
        )
        == "not_a_pdf"
    )
    bad = {"title": "Vidéo", "subject": "math", "level": "b8", "url": "http://insecure.example/v"}
    assert code(teacher.post("/api/v1/resources/videos", json=bad)) == "https_required"
    bad["url"] = "javascript:alert(1)"
    assert teacher.post("/api/v1/resources/videos", json=bad).status_code == 422


def test_hidden_content_disappears_for_students_but_not_for_its_author(
    signup: Signup, admin: TestClient
) -> None:
    teacher, _ = approved_teacher(signup, admin)
    resource_id = publish(teacher, "À revoir").json()["id"]
    student = student_with_level(signup, "b8")
    assert student.get("/api/v1/resources").json()["total"] == 1
    assert (
        admin.post(f"/api/v1/resources/{resource_id}/hidden", json={"hidden": True}).status_code
        == 200
    )
    assert student.get("/api/v1/resources").json()["total"] == 0
    assert student.get(f"/api/v1/resources/{resource_id}/file").status_code == 404
    assert (
        teacher.get("/api/v1/resources", params={"mine": True}).json()["items"][0]["hidden"] is True
    )
    assert (
        student.post(f"/api/v1/resources/{resource_id}/hidden", json={"hidden": False}).status_code
        == 403
    )
    admin.post(f"/api/v1/resources/{resource_id}/hidden", json={"hidden": False})
    assert student.get("/api/v1/resources").json()["total"] == 1


def test_authors_and_admins_delete_but_not_others(signup: Signup, admin: TestClient) -> None:
    teacher, _ = approved_teacher(signup, admin)
    other, _ = approved_teacher(signup, admin, "second@example.com")
    resource_id = publish(teacher).json()["id"]
    assert other.delete(f"/api/v1/resources/{resource_id}").status_code == 404
    assert teacher.delete(f"/api/v1/resources/{resource_id}").status_code == 204
    again = publish(teacher).json()["id"]
    assert admin.delete(f"/api/v1/resources/{again}").status_code == 204


def test_search_and_filters(signup: Signup, admin: TestClient) -> None:
    publish(admin, "Les fractions", "b8")
    publish(admin, "Les équations", "b8", subject="french")
    student = student_with_level(signup, "b8")
    assert student.get("/api/v1/resources", params={"q": "fraction"}).json()["total"] == 1
    assert student.get("/api/v1/resources", params={"subject": "french"}).json()["total"] == 1
    assert student.get("/api/v1/resources", params={"q": "100%"}).json()["total"] == 0


def test_registering_with_a_level_keeps_it_for_students_only(signup: Signup) -> None:
    student = signup("student", "eleve@example.com", birth_date=BIRTH, level="b9")
    assert student.get("/api/v1/auth/me").json()["user"]["level"] == "b9"
    parent = signup("parent", "parent@example.com", level="b9")
    assert parent.get("/api/v1/auth/me").json()["user"]["level"] is None
    assert PASSWORD


def test_the_cover_is_the_first_page_of_the_pdf(signup: Signup, admin: TestClient) -> None:
    reply = admin.post(
        "/api/v1/resources/files",
        params={
            "kind": "book",
            "title": "Manuel",
            "subject": "math",
            "level": "b8",
            "filename": "m.pdf",
        },
        content=real_pdf(),
        headers={"Content-Type": "application/pdf"},
    )
    url = f"/api/v1/resources/{reply.json()['id']}/cover"
    cover = admin.get(url)
    assert cover.status_code == 200 and cover.headers["content-type"] == "image/jpeg"
    image = Image.open(io.BytesIO(cover.content))
    assert image.format == "JPEG" and image.width == 480
    # Même règle d'accès que le fichier : une autre classe ne le voit pas.
    assert student_with_level(signup, "b9").get(url).status_code == 404
    assert student_with_level(signup, "b8", "autre@example.com").get(url).status_code == 200


def test_a_pdf_that_cannot_be_drawn_has_no_cover(admin: TestClient) -> None:
    resource_id = publish(admin, "Illisible", "b8", "book").json()["id"]
    for _ in range(2):  # le second essai ne recalcule rien : même réponse
        assert admin.get(f"/api/v1/resources/{resource_id}/cover").status_code == 404


def test_videos_have_no_cover(admin: TestClient) -> None:
    resource_id = video(admin).json()["id"]
    assert admin.get(f"/api/v1/resources/{resource_id}/cover").status_code == 404
