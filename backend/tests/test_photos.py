import io

from fastapi.testclient import TestClient
from PIL import Image

from tests.conftest import Signup
from tests.helpers import PROFILE, approved_teacher

UPLOAD = "/api/v1/teacher/profile/photo"
PNG = {"Content-Type": "image/png"}


def image(width: int = 800, height: int = 600, kind: str = "PNG", **options: object) -> bytes:
    output = io.BytesIO()
    Image.new("RGB", (width, height), "teal").save(output, kind, **options)
    return output.getvalue()


def test_photo_is_reviewed_before_the_public_sees_it(
    signup: Signup, admin: TestClient, client: TestClient
) -> None:
    teacher, teacher_id = approved_teacher(signup, admin)

    profile = teacher.post(UPLOAD, content=image(), headers=PNG).json()

    assert profile["status"] == "pending"
    url = profile["photo_url"]
    assert url.startswith(f"/api/v1/teachers/{teacher_id}/photo?v=")
    assert client.get(url).status_code == 404
    assert signup("student").get(url).status_code == 404
    assert teacher.get(url).status_code == 200
    assert admin.get(url).status_code == 200

    admin.post(f"/api/v1/admin/teachers/{teacher_id}/review", json={"approve": True})
    response = client.get(url)
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/jpeg"
    assert response.headers["x-content-type-options"] == "nosniff"


def test_photo_is_cropped_square_and_loses_its_metadata(signup: Signup) -> None:
    teacher = signup("teacher")
    teacher.put("/api/v1/teacher/profile", json=PROFILE)
    exif = Image.Exif()
    exif[0x010F] = "Camera maker"
    exif[0x8825] = {1: "N", 2: (34.0, 44.0, 0.0)}  # position GPS

    original = image(1600, 900, "JPEG", exif=exif)
    url = teacher.post(UPLOAD, content=original, headers={"Content-Type": "image/jpeg"}).json()[
        "photo_url"
    ]

    stored = Image.open(io.BytesIO(teacher.get(url).content))
    assert stored.format == "JPEG"
    assert stored.size == (512, 512)
    assert not stored.getexif()


def test_only_real_images_of_reasonable_size_are_accepted(signup: Signup) -> None:
    teacher = signup("teacher")
    teacher.put("/api/v1/teacher/profile", json=PROFILE)

    def send(content: bytes, content_type: str = "image/png") -> str:
        response = teacher.post(UPLOAD, content=content, headers={"Content-Type": content_type})
        return str(response.json()["error"]["code"])

    assert send(b"<svg/>", "image/svg+xml") == "not_an_image"
    assert send(b"%PDF-1.7 not an image") == "not_an_image"
    assert send(image()[:60]) == "not_an_image"
    assert send(image(kind="GIF")) == "not_an_image"
    assert send(b"x" * (5 * 1024 * 1024 + 1)) == "image_too_large"
    assert send(image(8000, 6000)) == "image_too_large"
    assert send(image(100, 100)) == "image_too_small"


def test_only_a_teacher_with_a_profile_may_send_a_photo(signup: Signup, client: TestClient) -> None:
    assert client.post(UPLOAD, content=image(), headers=PNG).status_code == 401
    assert signup("student").post(UPLOAD, content=image(), headers=PNG).status_code == 403
    response = signup("teacher").post(UPLOAD, content=image(), headers=PNG)
    assert response.json()["error"]["code"] == "profile_required"


def test_removing_the_photo_needs_no_new_review(signup: Signup, admin: TestClient) -> None:
    teacher, teacher_id = approved_teacher(signup, admin)
    url = teacher.post(UPLOAD, content=image(), headers=PNG).json()["photo_url"]
    admin.post(f"/api/v1/admin/teachers/{teacher_id}/review", json={"approve": True})

    assert teacher.delete(UPLOAD).status_code == 204

    profile = teacher.get("/api/v1/teacher/profile").json()
    assert profile["photo_url"] is None
    assert profile["status"] == "approved"
    assert teacher.get(url).status_code == 404


def test_each_new_photo_has_a_new_address(signup: Signup) -> None:
    teacher = signup("teacher")
    teacher.put("/api/v1/teacher/profile", json=PROFILE)

    first = teacher.post(UPLOAD, content=image(), headers=PNG).json()["photo_url"]
    second = teacher.post(UPLOAD, content=image(900, 900), headers=PNG).json()["photo_url"]

    assert first != second
