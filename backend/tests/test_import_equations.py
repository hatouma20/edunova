"""Équations Word (OMML) : converties en LaTeX dans le texte de la leçon."""

from xml.etree import ElementTree

import pytest
from fastapi.testclient import TestClient

from app.modules.courses import omml
from tests.conftest import Signup
from tests.helpers import approved_teacher
from tests.test_courses import COURSE
from tests.test_import_rich import MATH, URL, heading, paragraph, run, word

INTRO = "Dans le triangle ABC, on considère les relations suivantes entre les mesures."


def r(text: str, style: str | None = None) -> str:
    props = f'<m:rPr><m:sty m:val="{style}"/></m:rPr>' if style else ""
    return f"<m:r>{props}<m:t>{text}</m:t></m:r>"


def math(inner: str) -> str:
    return f"<m:oMath>{inner}</m:oMath>"


def latex(inner: str) -> str | None:
    root = ElementTree.fromstring(  # noqa: S314 - documents écrits par ce test
        f'<m:oMath xmlns:m="{MATH}">{inner}</m:oMath>'
    )
    return omml.to_latex(root)


def frac(top: str, bottom: str) -> str:
    return f"<m:f><m:num>{r(top)}</m:num><m:den>{r(bottom)}</m:den></m:f>"


@pytest.mark.parametrize(
    ("inner", "expected"),
    [
        (frac("a", "b"), r"\frac{a}{b}"),
        (f"<m:sSup><m:e>{r('x')}</m:e><m:sup>{r('2')}</m:sup></m:sSup>", "{x}^{2}"),
        (f"<m:sSub><m:e>{r('u')}</m:e><m:sub>{r('n')}</m:sub></m:sSub>", "{u}_{n}"),
        (
            f"<m:rad><m:radPr><m:degHide m:val='1'/></m:radPr><m:deg/><m:e>{r('x')}</m:e></m:rad>",
            r"\sqrt{x}",
        ),
        (f"<m:rad><m:deg>{r('3')}</m:deg><m:e>{r('x')}</m:e></m:rad>", r"\sqrt[3]{x}"),
        (f"<m:acc><m:e>{r('ABC')}</m:e></m:acc>", r"\widehat{ABC}"),
        (f"<m:acc><m:accPr><m:chr m:val='→'/></m:accPr><m:e>{r('AB')}</m:e></m:acc>", r"\vec{AB}"),
        (f"<m:bar><m:e>{r('AB')}</m:e></m:bar>", r"\overline{AB}"),
        (
            f"<m:nary><m:naryPr><m:chr m:val='∑'/></m:naryPr><m:sub>{r('i=1')}</m:sub>"
            f"<m:sup>{r('n')}</m:sup><m:e>{r('i')}</m:e></m:nary>",
            r"\sum_{i=1}^{n}{i}",
        ),
        (f"<m:d><m:e>{r('a+b')}</m:e></m:d>", r"\left( a+b \right)"),
        (
            "<m:d><m:dPr><m:begChr m:val='|'/><m:endChr m:val='|'/></m:dPr>"
            f"<m:e>{r('x')}</m:e></m:d>",
            r"\left\vert x \right\vert",
        ),
        (f"<m:func><m:fName>{r('cos', 'p')}</m:fName><m:e>{r('x')}</m:e></m:func>", r"\cos x"),
        (r("AB ≤ 2×CD"), r"AB \leq 2\times CD"),
        (r("α + β = 90°"), r"\alpha + \beta = 90^{\circ}"),
        (r("a|b"), r"a\vert b"),
        (r("5$ {x} #"), r"5 \{x\} \#"),
        (r("سم", None), r"\text{سم}"),
        (
            "<m:m><m:mr><m:e>"
            + r("1")
            + "</m:e><m:e>"
            + r("0")
            + "</m:e></m:mr><m:mr><m:e>"
            + r("0")
            + "</m:e><m:e>"
            + r("1")
            + "</m:e></m:mr></m:m>",
            r"\begin{matrix} 1 & 0 \\ 0 & 1 \end{matrix}",
        ),
    ],
)
def test_word_equations_become_latex(inner: str, expected: str) -> None:
    assert latex(inner) == expected


def test_nothing_that_could_break_out_of_the_formula_survives() -> None:
    nasty = r"\href{javascript:alert(1)}{x} $$ \input{/etc/passwd}"

    out = latex(r(nasty)) or ""

    assert "$" not in out and "\\href" not in out.replace(r"\backslash href", "")
    assert "\\input" not in out.replace(r"\backslash input", "")


def test_a_huge_or_absurdly_nested_equation_is_dropped_not_truncated() -> None:
    nested = r("x")
    for _ in range(60):
        nested = f"<m:sSup><m:e>{nested}</m:e><m:sup>{r('2')}</m:sup></m:sSup>"

    assert latex(nested) is None
    assert latex(r("x" * 3000)) is None
    assert latex("") is None


@pytest.fixture
def owner(signup: Signup, admin: TestClient) -> tuple[TestClient, str]:
    teacher, _ = approved_teacher(signup, admin)
    return teacher, str(teacher.post(URL, json=COURSE).json()["id"])


def import_math(owner: tuple[TestClient, str], body: str) -> str:
    teacher, course_id = owner
    data = word(heading("Les triangles") + paragraph(run(INTRO)) + body)
    response = teacher.post(f"{URL}/{course_id}/import", content=data)
    assert response.status_code == 200, response.text
    return str(response.json()["lessons"][0]["content"])


def test_inline_equations_stay_in_their_sentence(owner: tuple[TestClient, str]) -> None:
    body = paragraph(
        run("Alors "), math(frac("a", "b")), run(" est le rapport, avec "), math(r("x²"))
    )

    content = import_math(owner, body)

    assert r"Alors $\frac{a}{b}$ est le rapport, avec $x^{2}$" in content


def test_an_equation_alone_in_its_paragraph_is_a_display_block(
    owner: tuple[TestClient, str],
) -> None:
    body = (
        f"<w:p><m:oMathPara>{math(r('AB') + r('=') + r('CD'))}</m:oMathPara></w:p>"
        f"<w:p>{math(frac('1', '2'))}</w:p>"
    )

    content = import_math(owner, body)

    assert "$$AB=CD$$" in content
    assert r"$$\frac{1}{2}$$" in content


def test_equations_work_in_lists_tables_and_hyperlinks(owner: tuple[TestClient, str]) -> None:
    item = (
        '<w:p><w:pPr><w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr></w:pPr>'
        f"{run('Donc ')}{math(r('AB'))}</w:p>"
    )
    cell = f"<w:tc><w:p>{math(r('a|b'))}</w:p></w:tc>"
    table = f"<w:tbl><w:tr>{cell}<w:tc><w:p>{run('valeur')}</w:p></w:tc></w:tr></w:tbl>"
    link = f"<w:p><w:hyperlink>{run('voir ')}{math(r('x'))}</w:hyperlink></w:p>"

    content = import_math(owner, item + table + link)

    assert "- Donc $AB$" in content
    assert r"| $a\vert b$ | valeur |" in content
    assert "voir $x$" in content
