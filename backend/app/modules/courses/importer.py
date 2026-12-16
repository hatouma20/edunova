"""Import d'un document (PDF, Word) : le texte est lu puis découpé en leçons à relire.

Rien n'est enregistré ici : l'enseignant corrige les leçons proposées avant de les ajouter. Le
fichier est une saisie non fiable : taille bornée, format reconnu à son contenu (pas à son nom),
aucun code du document n'est exécuté.
"""

import io
import re
import resource
import shutil
import subprocess
import tempfile
import zipfile
from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree

import pypdfium2

from app.core.errors import ApiError

MAX_SIZE = 10 * 1024 * 1024
MAX_PAGES = 300
MAX_TEXT = 400_000
MAX_LESSONS = 40
LESSON_CHARS = 6_000  # taille visée d'une leçon quand le document n'a pas de titres
LESSON_LIMIT = 20_000  # limite du serveur pour une leçon
MAX_DOCX_UNPACKED = 60 * 1024 * 1024
DOC_TIMEOUT_SECONDS = 20
DOC_MEMORY = 512 * 1024 * 1024
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"

HEADING = re.compile(
    r"^(chapitre|chapter|le[cç]on|lesson|partie|part|section|unit[ée]|unit|"
    r"الدرس|الوحدة|الفصل|الباب|الجزء)\b|^(\d{1,2}|[IVX]{1,5})[.)]\s+\S",
    re.IGNORECASE,
)
SENTENCE_END = ".!?:;…؟)"
# Titres de secours, dans la langue du cours.
PART = {"fr": "Partie", "en": "Part", "ar": "جزء"}
INTRO = {"fr": "Introduction", "en": "Introduction", "ar": "مقدمة"}


@dataclass
class Block:
    text: str
    level: int | None = None  # niveau de titre (1 = le plus haut), None pour un paragraphe


def unreadable() -> ApiError:
    return ApiError(422, "import_unreadable", "This document could not be read")


def clean(text: str) -> str:
    text = text.replace("\x00", "").replace("\r\n", "\n").replace("\r", "\n")
    return "".join(c for c in text if c == "\n" or c == "\t" or c.isprintable() or c.isspace())


def reflow(lines: list[str]) -> list[str]:
    """Recolle les lignes coupées par la mise en page (ligne longue sans point final)."""
    paragraphs: list[str] = []
    for raw in lines:
        line = raw.strip()
        if not line:
            paragraphs.append("")
        elif (
            paragraphs
            and paragraphs[-1]
            and len(paragraphs[-1]) > 60
            and (paragraphs[-1][-1] not in SENTENCE_END and not HEADING.match(line))
        ):
            paragraphs[-1] += " " + line
        else:
            paragraphs.append(line)
    return [p for p in paragraphs if p]


def plain_blocks(lines: list[str]) -> list[Block]:
    blocks = []
    for paragraph in reflow(lines):
        is_title = (
            len(paragraph) <= 90 and paragraph[-1] not in SENTENCE_END and HEADING.match(paragraph)
        )
        blocks.append(Block(paragraph, 1 if is_title else None))
    return blocks


def from_pdf(data: bytes) -> list[Block]:
    try:
        document = pypdfium2.PdfDocument(data)
    except (pypdfium2.PdfiumError, ValueError) as error:
        raise unreadable() from error
    lines: list[str] = []
    try:
        for index in range(min(len(document), MAX_PAGES)):
            page = document[index]
            text = page.get_textpage().get_text_range()
            lines += clean(text).split("\n") + [""]
            if sum(map(len, lines)) > MAX_TEXT:
                break
    except pypdfium2.PdfiumError as error:
        raise unreadable() from error
    finally:
        document.close()
    return plain_blocks(lines)


def from_docx(data: bytes) -> list[Block]:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            if sum(item.file_size for item in archive.infolist()) > MAX_DOCX_UNPACKED:
                raise ApiError(413, "file_too_large", "The file is too large")
            xml = archive.read("word/document.xml")
        root = ElementTree.fromstring(xml)  # noqa: S314 - expat borne déjà l'expansion d'entités
    except (zipfile.BadZipFile, KeyError, ElementTree.ParseError, ValueError) as error:
        raise unreadable() from error
    blocks: list[Block] = []
    for paragraph in root.iter(f"{W}p"):
        text = ""
        for node in paragraph.iter():
            if node.tag == f"{W}t":
                text += node.text or ""
            elif node.tag in (f"{W}tab",):
                text += " "
            elif node.tag == f"{W}br":
                text += "\n"
        text = clean(text).strip()
        if not text:
            continue
        style = paragraph.find(f"{W}pPr/{W}pStyle")
        name = (style.get(f"{W}val") or "") if style is not None else ""
        match = re.fullmatch(r"(?:heading|titre|title)\s*(\d?)", name, re.IGNORECASE)
        blocks.append(Block(text, int(match.group(1) or 1) if match else None))
    return blocks


def from_doc(data: bytes) -> list[Block]:
    """L'ancien format Word est lu par `antiword`, avec temps et mémoire bornés."""
    program = shutil.which("antiword")
    if program is None:
        raise ApiError(415, "import_doc_unavailable", "Old .doc files are not supported here")

    def limits() -> None:
        resource.setrlimit(resource.RLIMIT_AS, (DOC_MEMORY, DOC_MEMORY))

    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "document.doc"
        path.write_bytes(data)
        try:
            done = subprocess.run(  # noqa: S603 - programme fixe, chemin créé par nous
                [program, "-m", "UTF-8.txt", "-w", "0", str(path)],
                capture_output=True,
                timeout=DOC_TIMEOUT_SECONDS,
                check=False,
                preexec_fn=limits,  # noqa: PLW1509
            )
        except subprocess.TimeoutExpired as error:
            raise unreadable() from error
    if done.returncode != 0:
        raise unreadable()
    return plain_blocks(clean(done.stdout.decode("utf-8", "replace")).split("\n"))


def read(data: bytes) -> list[Block]:
    """Choisit le lecteur d'après le contenu du fichier, jamais d'après son nom."""
    if len(data) > MAX_SIZE:
        raise ApiError(413, "file_too_large", "The file is too large")
    if data.startswith(b"%PDF-"):
        return from_pdf(data)
    if data.startswith(b"PK\x03\x04"):
        return from_docx(data)
    if data.startswith(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"):
        return from_doc(data)
    raise ApiError(415, "import_unsupported", "Only PDF and Word files are accepted")


def chunks(text: str, title: str) -> list[tuple[str, str]]:
    """Coupe un texte trop long en leçons de taille raisonnable, à la fin d'un paragraphe."""
    if len(text) <= LESSON_LIMIT:
        return [(title, text)]
    parts, current = [], ""
    for paragraph in text.split("\n\n"):
        while len(paragraph) > LESSON_LIMIT:  # un paragraphe démesuré : coupe sèche
            parts.append(paragraph[:LESSON_CHARS])
            paragraph = paragraph[LESSON_CHARS:]
        if current and len(current) + len(paragraph) > LESSON_CHARS:
            parts.append(current)
            current = ""
        current = f"{current}\n\n{paragraph}" if current else paragraph
    if current:
        parts.append(current)
    return [
        (title if i == 0 else f"{title} ({i + 1})", part.strip()) for i, part in enumerate(parts)
    ]


def short(text: str, limit: int = 120) -> str:
    one = " ".join(text.split())
    return one if len(one) <= limit else one[: limit - 1].rstrip() + "…"


def to_lessons(blocks: list[Block], language: str = "fr") -> tuple[list[tuple[str, str]], bool]:
    """Les leçons (titre, texte) et un drapeau : le document a été tronqué."""
    levels = sorted({b.level for b in blocks if b.level is not None})
    # Le niveau de titre qui découpe : le plus haut qui revient au moins deux fois.
    cut = next((lv for lv in levels if sum(b.level == lv for b in blocks) >= 2), None)
    lessons: list[tuple[str, str]] = []
    if cut is None:
        first = blocks[0].text
        titled = len(blocks) > 1 and len(first) <= 90
        body = (
            "\n\n".join(b.text for b in blocks[1:] if titled)
            if titled
            else "\n\n".join(b.text for b in blocks)
        )
        lessons = chunks(body, short(first, 80) if titled else f"{PART[language]} 1")
    else:
        title = ""
        section: list[str] = []
        for block in blocks:
            if block.level == cut:
                if title or section:
                    lessons += chunks("\n\n".join(section), title or INTRO[language])
                title, section = short(block.text, 150), []
            else:
                section.append(block.text)
        lessons += chunks("\n\n".join(section), title or INTRO[language])
    kept = [(t if len(t) >= 3 else PART[language], c) for t, c in lessons if len(c.strip()) >= 20]
    return kept[:MAX_LESSONS], len(kept) > MAX_LESSONS or sum(
        len(b.text) for b in blocks
    ) > MAX_TEXT
