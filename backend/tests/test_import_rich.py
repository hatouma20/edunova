"""Import enrichi : titres, gras, italique, listes, tableaux et images sont repris."""

import io
import re
import zipfile

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import text

from app.modules.courses import attachments, importer
from tests.conftest import Signup
from tests.helpers import approved_teacher
from tests.test_courses import COURSE, LESSON
from tests.test_import import send

NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
RELS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
MATH = "http://schemas.openxmlformats.org/officeDocument/2006/math"
DRAWING = "http://schemas.openxmlformats.org/drawingml/2006/main"
INTRO = "Une fraction représente une partie d'un tout. Elle s'écrit avec deux nombres."
URL = "/api/v1/teacher/courses"


def picture(size: int = 90, kind: str = "PNG") -> bytes:
    out = io.BytesIO()
    Image.effect_noise((size, size), 80).convert("RGB").save(out, kind)
    return out.getvalue()


def run(text_: str, bold: bool = False, italic: bool = False) -> str:
    props = ("<w:b/>" if bold else "") + ("<w:i/>" if italic else "")
    return f"<w:r><w:rPr>{props}</w:rPr><w:t xml:space='preserve'>{text_}</w:t></w:r>"


def word(body: str, media: dict[str, bytes] | None = None) -> bytes:
    xml = (
        f'<?xml version="1.0"?><w:document xmlns:w="{NS}" xmlns:r="{RELS}" '
        f'xmlns:a="{DRAWING}" xmlns:m="{MATH}">'
        f"<w:body>{body}</w:body></w:document>"
    )
    links = "".join(
        f'<Relationship Id="rId{i}" Target="media/{name}"/>' for i, name in enumerate(media or {})
    )
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as archive:
        archive.writestr("word/document.xml", xml)
        archive.writestr(
            "word/_rels/document.xml.rels",
            f'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            f"{links}</Relationships>",
        )
        for name, data in (media or {}).items():
            archive.writestr(f"word/media/{name}", data)
    return out.getvalue()


def heading(label: str) -> str:
    return f'<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr>{run(label)}</w:p>'


def paragraph(*runs: str) -> str:
    return f"<w:p>{''.join(runs)}</w:p>"


def inline_image(rid: str) -> str:
    return f'<w:p><w:r><w:drawing><a:blip r:embed="{rid}"/></w:drawing></w:r></w:p>'


@pytest.fixture
def owner(signup: Signup, admin: TestClient) -> tuple[TestClient, str]:
    teacher, _ = approved_teacher(signup, admin)
    return teacher, str(teacher.post(URL, json=COURSE).json()["id"])


def rich_document() -> bytes:
    bullets = "".join(
        '<w:p><w:pPr><w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr></w:pPr>'
        f"{run(item)}</w:p>"
        for item in ("le numérateur", "le dénominateur")
    )
    table = (
        "<w:tbl>"
        + "".join(
            "<w:tr>" + "".join(f"<w:tc><w:p>{run(cell)}</w:p></w:tc>" for cell in row) + "</w:tr>"
            for row in (("Fraction", "Valeur"), ("1/2", "0,5"))
        )
        + "</w:tbl>"
    )
    body = (
        heading("Les fractions")
        + paragraph(run(INTRO + " Retenir : "), run("le tout", bold=True), run(" et "))
        + paragraph(run("la part", italic=True), run(" ; calcul 2*3 = 6 et plus."))
        + bullets
        + table
        + inline_image("rId0")
        + heading("Les équations")
        + paragraph(run("Une équation est une égalité avec une inconnue, on isole l'inconnue."))
    )
    return word(body, {"schema.png": picture()})


def test_a_word_document_keeps_its_style_lists_tables_and_images(
    owner: tuple[TestClient, str],
) -> None:
    teacher, course_id = owner

    response = send(teacher, course_id, rich_document())

    assert response.status_code == 200
    first = response.json()["lessons"][0]["content"]
    assert "**le tout**" in first
    assert "*la part*" in first
    assert "2\\*3" in first  # un astérisque du document n'est pas un balisage
    assert "- le numérateur\n- le dénominateur" in first
    assert "| Fraction | Valeur |\n| 1/2 | 0,5 |" in first
    reference = re.search(r"!\[\]\(img:([0-9a-f-]{36})\)", first)
    assert reference is not None
    image = teacher.get(f"{URL.replace('/teacher', '')}/{course_id}/images/{reference.group(1)}")
    assert image.status_code == 200
    assert image.headers["content-type"] in ("image/jpeg", "image/png")
    assert image.headers["x-content-type-options"] == "nosniff"
    assert Image.open(io.BytesIO(image.content)).size == (90, 90)  # ré-encodée, lisible


def test_images_that_are_unreadable_or_tiny_are_left_out(owner: tuple[TestClient, str]) -> None:
    teacher, course_id = owner
    body = (
        heading("Les fractions")
        + paragraph(run(INTRO))
        + inline_image("rId0")
        + inline_image("rId1")
        + inline_image("rId2")
    )
    data = word(
        body, {"tiny.png": picture(10), "fake.png": b"<svg onload=alert(1)>", "x.emf": b"\x01"}
    )

    content = send(teacher, course_id, data).json()["lessons"][0]["content"]

    assert "img:" not in content
    assert content == INTRO


def test_only_people_who_can_read_the_course_see_its_images(
    signup: Signup, admin: TestClient, owner: tuple[TestClient, str]
) -> None:
    teacher, course_id = owner
    content = send(teacher, course_id, rich_document()).json()["lessons"][0]["content"]
    image = re.search(r"img:([0-9a-f-]{36})", content)
    assert image is not None
    url = f"/api/v1/courses/{course_id}/images/{image.group(1)}"

    assert signup("student").get(url).status_code == 404  # non inscrit
    assert TestClient(teacher.app).get(url).status_code == 401
    other, _ = approved_teacher(signup, admin, email="autre@example.com")
    assert other.get(url).status_code == 404
    elsewhere = (
        f"/api/v1/courses/{teacher.post(URL, json=COURSE).json()['id']}/images/{image.group(1)}"
    )
    assert teacher.get(elsewhere).status_code == 404  # une image appartient à son cours


def test_abandoned_images_are_cleaned_at_the_next_import(
    app: FastAPI, owner: tuple[TestClient, str]
) -> None:
    teacher, course_id = owner
    first = send(teacher, course_id, rich_document()).json()["lessons"][0]["content"]
    old = re.search(r"img:([0-9a-f-]{36})", first)
    assert old is not None
    with app.state.session_factory() as db:
        db.execute(text("UPDATE lesson_images SET created_at = now() - interval '2 hours'"))
        db.commit()

    send(teacher, course_id, rich_document())

    url = f"/api/v1/courses/{course_id}/images/{old.group(1)}"
    assert teacher.get(url).status_code == 404


def test_an_image_used_by_a_lesson_is_kept(app: FastAPI, owner: tuple[TestClient, str]) -> None:
    teacher, course_id = owner
    first = send(teacher, course_id, rich_document()).json()["lessons"][0]["content"]
    reference = re.search(r"!\[\]\(img:[0-9a-f-]{36}\)", first)
    assert reference is not None
    lesson = {**LESSON, "content": INTRO + "\n\n" + reference.group(0)}
    assert teacher.post(f"{URL}/{course_id}/lessons", json=lesson).status_code == 201
    with app.state.session_factory() as db:
        db.execute(text("UPDATE lesson_images SET created_at = now() - interval '2 hours'"))
        db.commit()

    send(teacher, course_id, rich_document())

    image_id = re.search(r"img:([0-9a-f-]{36})", first)
    assert image_id is not None
    url = f"/api/v1/courses/{course_id}/images/{image_id.group(1)}"
    assert teacher.get(url).status_code == 200


def pdf_with_image() -> bytes:
    side = 64
    pixels = bytes(
        (x * 4 % 256, y * 4 % 256, (x + y) % 256)[c]
        for y in range(side)
        for x in range(side)
        for c in range(3)
    )
    stream = (
        "BT /F1 12 Tf 72 720 Td 16 TL (Chapitre 1 Les fractions) Tj T* "
        "(Le denominateur dit en combien de parts on coupe le tout.) Tj ET "
        "q 128 0 0 128 72 500 cm /Im1 Do Q"
    )
    objects: list[bytes] = [
        b"<</Type/Catalog/Pages 2 0 R>>",
        b"<</Type/Pages/Kids[3 0 R]/Count 1>>",
        b"<</Type/Page/Parent 2 0 R/MediaBox[0 0 612 792]/Contents 4 0 R"
        b"/Resources<</Font<</F1 5 0 R>>/XObject<</Im1 6 0 R>>>>>>",
        f"<</Length {len(stream)}>>\nstream\n{stream}\nendstream".encode("latin-1"),
        b"<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>",
        f"<</Type/XObject/Subtype/Image/Width {side}/Height {side}/ColorSpace/DeviceRGB"
        f"/BitsPerComponent 8/Length {len(pixels)}>>\nstream\n".encode("latin-1")
        + pixels
        + b"\nendstream",
    ]
    out = b"%PDF-1.4\n"
    for number, body in enumerate(objects, start=1):
        out += f"{number} 0 obj\n".encode() + body + b"\nendobj\n"
    return out + b"trailer\n<</Root 1 0 R/Size 7>>\n%%EOF\n"


def test_a_pdf_keeps_its_images_after_the_text_of_their_page(owner: tuple[TestClient, str]) -> None:
    teacher, course_id = owner

    response = send(teacher, course_id, pdf_with_image())

    assert response.status_code == 200
    lessons = response.json()["lessons"]
    content = " ".join(lesson["content"] for lesson in lessons)
    assert "Le denominateur dit en combien de parts on coupe le tout." in content
    reference = re.search(r"!\[\]\(img:([0-9a-f-]{36})\)", content)
    assert reference is not None
    image = teacher.get(f"/api/v1/courses/{course_id}/images/{reference.group(1)}")
    assert image.status_code == 200


def lesson_of(teacher: TestClient, course_id: str) -> str:
    return str(teacher.post(f"{URL}/{course_id}/lessons", json=LESSON).json()["id"])


def attach(teacher: TestClient, lesson_id: str, data: bytes, kind: str, name: str):  # type: ignore[no-untyped-def]
    return teacher.post(
        f"{URL}/lessons/{lesson_id}/attachments".replace(URL, "/api/v1/teacher"),
        params={"filename": name},
        content=data,
        headers={"Content-Type": kind},
    )


def test_the_original_word_file_can_be_attached_and_is_downloaded_not_displayed(
    owner: tuple[TestClient, str],
) -> None:
    teacher, course_id = owner
    lesson_id = lesson_of(teacher, course_id)

    response = attach(teacher, lesson_id, rich_document(), attachments.DOCX, "Cours fractions.docx")

    assert response.status_code == 201
    assert response.json()["filename"] == "Cours fractions.docx"
    download = teacher.get(f"/api/v1/attachments/{response.json()['id']}", params={"view": "true"})
    assert download.headers["content-type"] == attachments.DOCX
    assert download.headers["content-disposition"].startswith("attachment;")


def test_a_word_file_with_code_or_a_wrong_type_is_refused(owner: tuple[TestClient, str]) -> None:
    teacher, course_id = owner
    lesson_id = lesson_of(teacher, course_id)
    macro = io.BytesIO()
    with zipfile.ZipFile(macro, "w") as archive:
        archive.writestr("word/document.xml", "<x/>")
        archive.writestr("word/vbaProject.bin", b"\x00")

    assert (
        attach(teacher, lesson_id, macro.getvalue(), attachments.DOCX, "a.docx").status_code == 415
    )
    assert (
        attach(teacher, lesson_id, rich_document(), "application/pdf", "a.pdf").status_code == 415
    )
    assert attach(teacher, lesson_id, b"%PDF-1.7\n", attachments.DOCX, "a.docx").status_code == 415
    assert attach(teacher, lesson_id, b"MZ", "application/x-msdownload", "a.exe").status_code == 415


def test_a_pdf_can_be_kept_page_by_page_as_images(owner: tuple[TestClient, str]) -> None:
    teacher, course_id = owner

    response = teacher.post(
        f"{URL}/{course_id}/import",
        params={"mode": "pages", "name": "الدّرس 3 - المثلّثات المتقايسة.pdf"},
        content=pdf_with_image(),
    )

    assert response.status_code == 200
    lessons = response.json()["lessons"]
    assert [lesson["title"] for lesson in lessons] == ["الدّرس 3 - المثلّثات المتقايسة"]
    reference = re.fullmatch(r"!\[1/1\]\(img:([0-9a-f-]{36})\)", lessons[0]["content"])
    assert reference is not None  # une page, une image, aucun texte lu
    image = teacher.get(f"/api/v1/courses/{course_id}/images/{reference.group(1)}")
    assert image.headers["content-type"] == "image/jpeg"
    page = Image.open(io.BytesIO(image.content))
    assert page.size[0] == 1100  # la page entière, à la largeur d'affichage


def test_long_pdfs_are_cut_into_lessons_and_a_missing_name_gets_a_title(
    monkeypatch: pytest.MonkeyPatch, owner: tuple[TestClient, str]
) -> None:
    teacher, course_id = owner
    monkeypatch.setattr(importer, "PAGES_PER_LESSON", 1)
    data = pdf_two_pages()

    lessons = teacher.post(
        f"{URL}/{course_id}/import", params={"mode": "pages"}, content=data
    ).json()["lessons"]

    assert [lesson["title"] for lesson in lessons] == ["Cours (1)", "Cours (2)"]


def test_the_pages_mode_leaves_word_files_and_bad_modes_alone(
    owner: tuple[TestClient, str],
) -> None:
    teacher, course_id = owner
    url = f"{URL}/{course_id}/import"

    word_file = teacher.post(url, params={"mode": "pages"}, content=rich_document())
    assert "**le tout**" in word_file.json()["lessons"][0]["content"]  # lu comme d'habitude
    assert teacher.post(url, params={"mode": "nope"}, content=b"x").status_code == 422
    broken = teacher.post(url, params={"mode": "pages"}, content=b"%PDF-1.4 nothing")
    assert broken.json()["error"]["code"] == "import_unreadable"


def pdf_two_pages() -> bytes:
    objects = [
        "<</Type/Catalog/Pages 2 0 R>>",
        "<</Type/Pages/Kids[3 0 R 4 0 R]/Count 2>>",
        "<</Type/Page/Parent 2 0 R/MediaBox[0 0 612 792]>>",
        "<</Type/Page/Parent 2 0 R/MediaBox[0 0 612 792]>>",
    ]
    out = "%PDF-1.4\n" + "".join(f"{i + 1} 0 obj\n{b}\nendobj\n" for i, b in enumerate(objects))
    return (out + "trailer\n<</Root 1 0 R/Size 5>>\n%%EOF\n").encode("latin-1")
