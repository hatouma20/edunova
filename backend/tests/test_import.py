"""Import d'un PDF ou d'un document Word : des leçons proposées, jamais enregistrées seules."""

import io
import subprocess
import zipfile
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.modules.courses import importer, pdf_faithful
from tests.conftest import Signup
from tests.helpers import approved_teacher
from tests.test_courses import COURSE

FRACTIONS = (
    "Une fraction représente une partie d'un tout. "
    "Le dénominateur dit en combien de parts on coupe."
)
EQUATIONS = (
    "Une équation est une égalité avec une inconnue. On isole l'inconnue en gardant l'équilibre."
)


def pdf(lines: list[str]) -> bytes:
    return pdf_from(
        "BT /F1 12 Tf 72 720 Td 16 TL\n" + "\n".join(f"({line}) Tj T*" for line in lines) + "\nET"
    )


def pdf_from(stream: str) -> bytes:
    objects = [
        "<</Type/Catalog/Pages 2 0 R>>",
        "<</Type/Pages/Kids[3 0 R]/Count 1>>",
        "<</Type/Page/Parent 2 0 R/MediaBox[0 0 612 792]/Contents 4 0 R"
        "/Resources<</Font<</F1 5 0 R>>>>>>",
        f"<</Length {len(stream)}>>\nstream\n{stream}\nendstream",
        "<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>",
    ]
    out = "%PDF-1.4\n" + "".join(
        f"{i + 1} 0 obj\n{body}\nendobj\n" for i, body in enumerate(objects)
    )
    return (out + "trailer\n<</Root 1 0 R/Size 6>>\n%%EOF\n").encode("latin-1")


def docx(paragraphs: list[tuple[str, str | None]]) -> bytes:
    ns = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
    body = ""
    for text, style in paragraphs:
        props = f'<w:pPr><w:pStyle w:val="{style}"/></w:pPr>' if style else ""
        body += f"<w:p>{props}<w:r><w:t>{text}</w:t></w:r></w:p>"
    xml = f'<?xml version="1.0"?><w:document xmlns:w="{ns}"><w:body>{body}</w:body></w:document>'
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as archive:
        archive.writestr("word/document.xml", xml)
    return out.getvalue()


def send(teacher: TestClient, course_id: str, data: bytes) -> Any:
    return teacher.post(f"/api/v1/teacher/courses/{course_id}/import", content=data)


@pytest.fixture
def owner(signup: Signup, admin: TestClient) -> tuple[TestClient, str]:
    teacher, _ = approved_teacher(signup, admin)
    return teacher, str(teacher.post("/api/v1/teacher/courses", json=COURSE).json()["id"])


def test_a_word_document_is_split_at_its_headings(owner: tuple[TestClient, str]) -> None:
    teacher, course_id = owner
    data = docx(
        [
            ("Les fractions", "Heading1"),
            (FRACTIONS, None),
            ("Les équations", "Heading1"),
            (EQUATIONS, None),
        ]
    )

    response = send(teacher, course_id, data)

    assert response.status_code == 200
    assert response.json() == {
        "lessons": [
            {"title": "Les fractions", "content": FRACTIONS},
            {"title": "Les équations", "content": EQUATIONS},
        ],
        "truncated": False,
    }
    # Rien n'est enregistré : c'est l'enseignant qui ajoutera les leçons.
    assert teacher.get("/api/v1/teacher/courses").json()[0]["lessons"] == []


def test_a_pdf_is_read_and_split_at_its_numbered_titles(owner: tuple[TestClient, str]) -> None:
    teacher, course_id = owner
    # Police standard sans accents : le texte du fichier d'essai reste en ASCII.
    plain = "Le denominateur dit en combien de parts on coupe le tout."
    data = pdf(
        [
            "Chapitre 1 Les fractions",
            plain,
            "Chapitre 2 Les equations",
            "On isole l'inconnue des deux cotes.",
        ]
    )

    response = send(teacher, course_id, data)

    lessons = response.json()["lessons"]
    assert [lesson["title"] for lesson in lessons] == [
        "Chapitre 1 Les fractions",
        "Chapitre 2 Les equations",
    ]
    assert lessons[0]["content"] == plain


def test_text_without_titles_becomes_one_lesson(owner: tuple[TestClient, str]) -> None:
    teacher, course_id = owner

    lessons = send(teacher, course_id, docx([(FRACTIONS, None), (EQUATIONS, None)])).json()[
        "lessons"
    ]

    assert len(lessons) == 1
    assert EQUATIONS in lessons[0]["content"]


def test_a_long_text_is_cut_into_several_lessons(owner: tuple[TestClient, str]) -> None:
    teacher, course_id = owner
    paragraphs = [(f"Paragraphe {i}. " + "Texte de cours. " * 120, None) for i in range(12)]

    lessons = send(teacher, course_id, docx(paragraphs)).json()["lessons"]

    assert len(lessons) > 1
    assert all(len(lesson["content"]) <= importer.LESSON_LIMIT for lesson in lessons)


def test_an_exam_paper_is_cut_into_parts_that_fit_a_question(owner: tuple[TestClient, str]) -> None:
    teacher, course_id = owner
    paragraphs = [
        ("Exercice 1", "Heading1"),
        *[(f"Question {i}. " + "Calculer. " * 60, None) for i in range(8)],
    ]
    paragraphs += [
        ("Exercice 2", "Heading1"),
        ("Résoudre l'équation 2x + 3 = 7 et vérifier.", None),
    ]

    response = teacher.post(
        f"/api/v1/teacher/courses/{course_id}/import?target=question", content=docx(paragraphs)
    )

    lessons = response.json()["lessons"]
    assert response.status_code == 200 and len(lessons) >= 3
    assert all(len(lesson["content"]) <= importer.QUESTION_LIMIT for lesson in lessons)
    assert lessons[0]["title"] == "Exercice 1"
    assert "2x + 3 = 7" in lessons[-1]["content"]
    # Rien n'est perdu : tous les paragraphes se retrouvent dans les parties.
    joined = " ".join(lesson["content"] for lesson in lessons)
    assert all(f"Question {i}." in joined for i in range(8))


def test_a_30_mb_document_is_accepted_by_the_size_limit() -> None:
    assert importer.MAX_SIZE == 30 * 1024 * 1024


def test_the_format_comes_from_the_content_not_the_name(owner: tuple[TestClient, str]) -> None:
    teacher, course_id = owner

    for data in (b"just some text", b"", b"MZ\x90\x00" + b"0" * 100):
        response = send(teacher, course_id, data)
        assert (response.status_code, response.json()["error"]["code"]) == (
            415,
            "import_unsupported",
        )
    broken = send(teacher, course_id, b"%PDF-1.4 not really a pdf")
    assert (broken.status_code, broken.json()["error"]["code"]) == (422, "import_unreadable")
    empty = send(teacher, course_id, docx([]))
    assert (empty.status_code, empty.json()["error"]["code"]) == (422, "import_empty")


def test_a_document_that_is_too_big_is_refused(owner: tuple[TestClient, str]) -> None:
    teacher, course_id = owner

    response = send(teacher, course_id, b"%PDF-" + b"0" * (importer.MAX_SIZE + 1))

    assert (response.status_code, response.json()["error"]["code"]) == (413, "file_too_large")


def test_a_zip_that_unpacks_to_too_much_is_refused(
    owner: tuple[TestClient, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    teacher, course_id = owner
    monkeypatch.setattr(importer, "MAX_DOCX_UNPACKED", 100)

    response = send(teacher, course_id, docx([("Les fractions", "Heading1")] * 3))

    assert (response.status_code, response.json()["error"]["code"]) == (413, "file_too_large")


def test_an_old_doc_goes_through_antiword(
    owner: tuple[TestClient, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    teacher, course_id = owner
    ole = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"0" * 64
    seen: list[list[str]] = []

    def fake_run(command: list[str], **_: object) -> subprocess.CompletedProcess[bytes]:
        seen.append(command)
        text = (
            f"Chapitre 1 Les fractions\n\n{FRACTIONS}\n\nChapitre 2 Les equations\n\n{EQUATIONS}\n"
        )
        return subprocess.CompletedProcess(command, 0, text.encode(), b"")

    monkeypatch.setattr(importer.shutil, "which", lambda _: "/usr/bin/antiword")
    monkeypatch.setattr(importer.subprocess, "run", fake_run)

    lessons = send(teacher, course_id, ole).json()["lessons"]

    assert [lesson["title"] for lesson in lessons] == [
        "Chapitre 1 Les fractions",
        "Chapitre 2 Les equations",
    ]
    assert seen[0][0] == "/usr/bin/antiword"


def test_an_old_doc_without_the_tool_or_that_fails_is_reported(
    owner: tuple[TestClient, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    teacher, course_id = owner
    ole = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"0" * 64

    monkeypatch.setattr(importer.shutil, "which", lambda _: None)
    assert send(teacher, course_id, ole).json()["error"]["code"] == "import_doc_unavailable"

    def timeout(command: list[str], **_: object) -> None:
        raise subprocess.TimeoutExpired(command, 20)

    monkeypatch.setattr(importer.shutil, "which", lambda _: "/usr/bin/antiword")
    monkeypatch.setattr(importer.subprocess, "run", timeout)
    assert send(teacher, course_id, ole).json()["error"]["code"] == "import_unreadable"


def test_only_the_author_may_import(signup: Signup, admin: TestClient) -> None:
    teacher, _ = approved_teacher(signup, admin)
    course_id = str(teacher.post("/api/v1/teacher/courses", json=COURSE).json()["id"])
    intruder, _ = approved_teacher(signup, admin, "other@example.com")
    data = docx([(FRACTIONS, None)])

    assert send(intruder, course_id, data).status_code == 404
    assert send(signup("student"), course_id, data).status_code == 403


def at(x: int, y: int, text: str) -> str:
    return f"BT /F1 12 Tf {x} {y} Td ({text}) Tj ET\n"


FIGURE = "200 450 m 320 450 l 260 560 l h S\n"  # un triangle tracé : ce n'est pas une image du PDF
BEFORE = "The triangle ABC has three sides and three angles that we study here."
AFTER = "The sum of the three angles of a triangle is always one hundred and eighty."


def faithful(teacher: TestClient, course_id: str, data: bytes, **query: str) -> Any:
    params = "&".join(["mode=faithful", *(f"{k}={v}" for k, v in query.items())])
    return teacher.post(f"/api/v1/teacher/courses/{course_id}/import?{params}", content=data)


def test_faithful_keeps_readable_text_and_turns_a_drawing_into_an_exact_image(
    owner: tuple[TestClient, str],
) -> None:
    teacher, course_id = owner
    stream = at(72, 720, BEFORE) + FIGURE + at(72, 380, AFTER)
    response = faithful(teacher, course_id, pdf_from(stream))
    assert response.status_code == 200, response.text
    lesson = response.json()["lessons"][0]
    figure, last = lesson["content"].split("\n\n")  # la première ligne titre la leçon
    assert lesson["title"] == BEFORE and last == AFTER
    assert figure.startswith("![](img:") and figure.endswith(")")
    image = teacher.get(f"/api/v1/courses/{course_id}/images/{figure[8:-1]}")
    assert image.status_code == 200
    assert image.headers["content-type"] == "image/png"


def test_faithful_turns_a_stacked_fraction_into_an_image(owner: tuple[TestClient, str]) -> None:
    teacher, course_id = owner
    fraction = at(100, 600, "1") + "95 596 m 115 596 l S\n" + at(100, 586, "2")
    stream = at(72, 720, BEFORE) + fraction + at(72, 500, AFTER)
    content = faithful(teacher, course_id, pdf_from(stream)).json()["lessons"][0]["content"]
    parts = content.split("\n\n")
    assert len(parts) == 2 and parts[0].startswith("![](img:") and parts[1] == AFTER


def test_faithful_on_a_plain_text_pdf_gives_the_same_text_and_no_image(
    owner: tuple[TestClient, str],
) -> None:
    teacher, course_id = owner
    data = pdf([BEFORE, AFTER])
    plain = send(teacher, course_id, data).json()["lessons"]
    exact = faithful(teacher, course_id, data).json()["lessons"]
    assert exact == plain
    assert "img:" not in exact[0]["content"]


def test_faithful_also_cuts_an_exam_into_parts_that_fit_a_question(
    owner: tuple[TestClient, str],
) -> None:
    teacher, course_id = owner
    stream = "".join(at(72, 760 - 30 * i, f"{BEFORE} {i}") + FIGURE for i in range(1))
    response = faithful(teacher, course_id, pdf_from(stream), target="question", name="Examen.pdf")
    assert response.status_code == 200
    for lesson in response.json()["lessons"]:
        assert len(lesson["content"]) + len(lesson["title"]) <= 2000


def test_faithful_leaves_a_word_document_as_it_is(owner: tuple[TestClient, str]) -> None:
    teacher, course_id = owner
    data = docx(
        [
            ("Chapitre 1", "Heading1"),
            (FRACTIONS, None),
            ("Chapitre 2", "Heading1"),
            (EQUATIONS, None),
        ]
    )
    response = faithful(teacher, course_id, data)
    assert [lesson["title"] for lesson in response.json()["lessons"]] == [
        "Chapitre 1",
        "Chapitre 2",
    ]


def test_right_to_left_and_lost_symbols_are_never_trusted_as_text() -> None:
    def chars(text: str) -> list[pdf_faithful.Char]:
        return [pdf_faithful.Char(c, 10.0 * i, 0, 10.0 * i + 8, 10) for i, c in enumerate(text)]

    assert pdf_faithful.readable(chars("Un triangle ABC"))
    assert not pdf_faithful.readable(chars("المثلثات المتقايسة"))
    assert not pdf_faithful.readable(
        chars("AB \uf05bAC\uf05d")
    )  # crochets d'une police de formules
    assert not pdf_faithful.readable(chars("lettre \ufffd"))


def test_a_scanned_page_stays_an_image_even_with_a_text_layer() -> None:
    page = pdf_faithful.Band(10, 30, [pdf_faithful.Char("a", 0, 10, 8, 30)])
    ink = pdf_faithful.Image.new("L", (100, 60), 255)
    pdf_faithful.classify(ink, [page], [(0.0, 0.0, 100.0, 60.0)], [])
    assert page.kind == "image"
