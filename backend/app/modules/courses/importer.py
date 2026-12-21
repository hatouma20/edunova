"""Import d'un document (PDF, Word) : le contenu est lu puis découpé en leçons à relire.

Le texte garde son titre, son gras, son italique, ses listes et ses tableaux (un balisage simple,
voir `RichText.vue`) et les images sont reprises. Rien n'est enregistré ici : l'enseignant corrige
les leçons proposées avant de les ajouter. Le fichier est une saisie non fiable : taille bornée,
format reconnu à son contenu (pas à son nom), aucun code du document n'est exécuté, les images sont
décodées puis ré-encodées (rien du fichier d'origine n'est servi tel quel).
"""

import hashlib
import io
import posixpath
import re
import resource
import shutil
import subprocess
import tempfile
import warnings
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from xml.etree import ElementTree

import pypdfium2
import pypdfium2.raw as pdfium_c
from PIL import Image

from app.core.errors import ApiError
from app.modules.courses.omml import M, to_latex

MAX_SIZE = 30 * 1024 * 1024
MAX_PAGES = 300
MAX_TEXT = 400_000
MAX_LESSONS = 40
LESSON_CHARS = 6_000  # taille visée d'une leçon quand le document n'a pas de titres
LESSON_LIMIT = 20_000  # limite du serveur pour une leçon
QUESTION_LIMIT = 1_700  # une question d'examen : 2 000 caractères au plus, titre compris
MAX_DOCX_UNPACKED = 120 * 1024 * 1024
DOC_TIMEOUT_SECONDS = 20
DOC_MEMORY = 512 * 1024 * 1024
MAX_IMAGES = 30
MAX_IMAGE_SOURCE = 15 * 1024 * 1024
MAX_IMAGE_BYTES = 1_500_000  # taille d'une image une fois ré-encodée
MAX_IMAGE_SIDE = 1600
MIN_IMAGE_SIDE = 48  # en dessous : puce, filet, icône
MAX_IMAGE_PAGES = 120
MAX_PAGE_IMAGES = 60  # pages gardées en image (mode « mise en page »)
PAGES_PER_LESSON = 10
PAGE_WIDTH = 1100
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
V = "{urn:schemas-microsoft-com:vml}"
Image.MAX_IMAGE_PIXELS = 40_000_000

HEADING = re.compile(
    r"^(chapitre|chapter|le[cç]on|lesson|partie|part|section|unit[ée]|unit|"
    r"الدرس|الوحدة|الفصل|الباب|الجزء)\b|^(\d{1,2}|[IVX]{1,5})[.)]\s+\S",
    re.IGNORECASE,
)
SENTENCE_END = ".!?:;…؟)"
IMAGE_LINE = re.compile(r"!\[\]\(img:\d+\)")
IMAGE_WEIGHT = 120  # une image compte autant de caractères : sa ligne s'allonge à l'enregistrement
# Titres de secours, dans la langue du cours.
PART = {"fr": "Partie", "en": "Part", "ar": "جزء"}
INTRO = {"fr": "Introduction", "en": "Introduction", "ar": "مقدمة"}


@dataclass
class Block:
    text: str  # texte balisé (**gras**, *italique*, - liste, | tableau |, ![](img:N))
    level: int | None = None  # niveau de titre (1 = le plus haut), None pour un paragraphe


@dataclass
class Picture:
    data: bytes
    content_type: str


@dataclass
class Document:
    blocks: list[Block]
    pictures: list[Picture] = field(default_factory=list)


class Pictures:
    """Images d'un document : ré-encodées, sans doublon, en nombre borné."""

    def __init__(self) -> None:
        self.items: list[Picture] = []
        self.known: dict[str, int] = {}

    def add(self, source: bytes) -> int | None:
        key = hashlib.sha1(source, usedforsecurity=False).hexdigest()
        if key in self.known:
            return self.known[key]
        if len(self.items) >= MAX_IMAGES or len(source) > MAX_IMAGE_SOURCE:
            return None
        encoded = encode_image(source)
        if encoded is None:
            return None
        self.items.append(encoded)
        self.known[key] = len(self.items) - 1
        return len(self.items) - 1


def jpeg(image: Image.Image) -> Picture | None:
    """JPEG sous la taille limite, en baissant la qualité si besoin."""
    for quality in (80, 65, 50):
        out = io.BytesIO()
        image.save(out, "JPEG", quality=quality)
        if out.tell() <= MAX_IMAGE_BYTES:
            return Picture(out.getvalue(), "image/jpeg")
    return None


def encode_image(source: bytes) -> Picture | None:
    """Décode l'image puis la ré-encode en JPEG ou PNG : le contenu d'origine n'est jamais servi."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(source), formats=("PNG", "JPEG", "GIF", "BMP")) as image:
                image.load()
                if min(image.size) < MIN_IMAGE_SIDE:
                    return None
                transparent = image.mode in ("RGBA", "LA", "PA") or "transparency" in image.info
                flat = image.convert("RGBA" if transparent else "RGB")
        flat.thumbnail((MAX_IMAGE_SIDE, MAX_IMAGE_SIDE))
        out = io.BytesIO()
        if transparent:
            flat.save(out, "PNG", optimize=True)
            kind = "image/png"
        else:
            kind = "image/jpeg"
            for quality in (85, 70, 55):
                out = io.BytesIO()
                flat.save(out, "JPEG", quality=quality)
                if out.tell() <= MAX_IMAGE_BYTES:
                    break
        if out.tell() > MAX_IMAGE_BYTES:
            return None
        return Picture(out.getvalue(), kind)
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError, Warning):
        return None


def esc(text: str) -> str:
    """Un astérisque du document n'est pas un balisage."""
    return text.replace("*", "\\*")


def plain(text: str) -> str:
    """Texte sans balisage, pour un titre."""
    return re.sub(r"\*\*(.+?)\*\*", r"\1", text).replace("\\*", "*").lstrip("#- ").strip()


def picture_block(index: int, alt: str = "") -> Block:
    alt = re.sub(r"[\[\]()\n]", " ", alt).strip()[:100]
    return Block(f"![{alt}](img:{index})")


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
            and not line.startswith("![")
            and not paragraphs[-1].startswith("![")
            and (paragraphs[-1][-1] not in SENTENCE_END and not HEADING.match(line))
        ):
            paragraphs[-1] += " " + line
        else:
            paragraphs.append(line)
    return [p for p in paragraphs if p]


def plain_blocks(lines: list[str]) -> list[Block]:
    blocks = []
    for paragraph in reflow(lines):
        if IMAGE_LINE.fullmatch(paragraph):
            blocks.append(Block(paragraph))
            continue
        is_title = (
            len(paragraph) <= 90 and paragraph[-1] not in SENTENCE_END and HEADING.match(paragraph)
        )
        blocks.append(Block(esc(paragraph), 1 if is_title else None))
    return blocks


def pdf_images(page: pypdfium2.PdfPage, pictures: Pictures) -> list[int]:
    """Les images de la page, dans l'ordre où le fichier les range."""
    found: list[int] = []
    for obj in page.get_objects(filter=[pdfium_c.FPDF_PAGEOBJ_IMAGE], max_depth=3):
        try:
            width, height = obj.get_px_size()
            if min(width, height) < MIN_IMAGE_SIDE or width * height > Image.MAX_IMAGE_PIXELS:
                continue
            out = io.BytesIO()
            obj.get_bitmap(render=False).to_pil().save(out, "PNG")
        except (pypdfium2.PdfiumError, ValueError, OSError, RuntimeError):
            continue
        index = pictures.add(out.getvalue())
        if index is not None and index not in found:
            found.append(index)
    return found


def from_pdf(data: bytes) -> Document:
    """Texte page par page ; les images d'une page suivent son texte (le fichier d'origine, lui,
    reste joint à la leçon pour la mise en page exacte)."""
    try:
        document = pypdfium2.PdfDocument(data)
    except (pypdfium2.PdfiumError, ValueError) as error:
        raise unreadable() from error
    pictures = Pictures()
    texts: list[list[str]] = []
    images: list[list[int]] = []
    try:
        for index in range(min(len(document), MAX_PAGES)):
            page = document[index]
            texts.append(clean(page.get_textpage().get_text_range()).split("\n"))
            images.append(pdf_images(page, pictures) if index < MAX_IMAGE_PAGES else [])
            if sum(len(line) for page_lines in texts for line in page_lines) > MAX_TEXT:
                break
    except pypdfium2.PdfiumError as error:
        raise unreadable() from error
    finally:
        document.close()
    # Une image qui revient sur plusieurs pages (logo, filigrane) est un décor, pas du contenu.
    pages_with = {i: sum(i in page for page in images) for page in images for i in page}
    lines: list[str] = []
    for page_lines, page_images in zip(texts, images, strict=True):
        lines += page_lines + [""]
        for i in page_images:
            if len(texts) < 3 or pages_with[i] < 3:
                lines += [f"![](img:{i})", ""]
    return Document(plain_blocks(lines), pictures.items)


def pdf_pages(data: bytes) -> tuple[Document, bool]:
    """Chaque page du PDF devient une image : formules, schémas et mise en page restent exacts.

    Pour les cours dont le texte ne s'extrait pas (maths, schémas dessinés). Le drapeau dit que
    le document a plus de pages que la limite."""
    try:
        document = pypdfium2.PdfDocument(data)
    except (pypdfium2.PdfiumError, ValueError) as error:
        raise unreadable() from error
    pictures: list[Picture] = []
    blocks: list[Block] = []
    try:
        total = len(document)
        for index in range(min(total, MAX_PAGE_IMAGES)):
            page = document[index]
            scale = min(2.5, PAGE_WIDTH / (page.get_width() or 595))
            picture = jpeg(page.render(scale=scale).to_pil().convert("RGB"))
            if picture is None:
                raise unreadable()
            pictures.append(picture)
            blocks.append(picture_block(index, f"{index + 1}/{total}"))
    except (pypdfium2.PdfiumError, ValueError, OSError, MemoryError) as error:
        raise unreadable() from error
    finally:
        document.close()
    return Document(blocks, pictures), total > MAX_PAGE_IMAGES


def on(properties: ElementTree.Element | None, tag: str) -> bool:
    """Une propriété d'exécution Word (gras, italique) est-elle active ?"""
    node = properties.find(f"{W}{tag}") if properties is not None else None
    return node is not None and node.get(f"{W}val") not in ("0", "false", "off")


def marked(segments: list[tuple[str, bool, bool]]) -> str:
    """Fusionne les passages de même style puis les balise (les espaces restent dehors)."""
    merged: list[tuple[str, bool, bool]] = []
    for text, bold, italic in segments:
        if merged and merged[-1][1:] == (bold, italic):
            merged[-1] = (merged[-1][0] + text, bold, italic)
        else:
            merged.append((text, bold, italic))
    out = ""
    for text, bold, italic in merged:
        core = text.strip()
        if not core or text.strip("\n") == "":
            out += text
            continue
        start = text[: len(text) - len(text.lstrip())]
        end = text[len(text.rstrip()) :]
        core = f"**{core}**" if bold else f"*{core}*" if italic else core
        out += start + core + end
    return out


class Word:
    """Lecture d'un .docx : titres, styles, listes, tableaux et images, dans l'ordre du document."""

    def __init__(self, archive: zipfile.ZipFile) -> None:
        self.archive = archive
        self.pictures = Pictures()
        self.links = self.relations()
        self.numbering = self.numbers()

    def xml(self, name: str) -> ElementTree.Element | None:
        try:
            return ElementTree.fromstring(self.archive.read(name))  # noqa: S314 - expat borne
        except (KeyError, ElementTree.ParseError):
            return None

    def relations(self) -> dict[str, str]:
        root = self.xml("word/_rels/document.xml.rels")
        if root is None:
            return {}
        return {
            node.get("Id", ""): node.get("Target", "")
            for node in root
            if node.get("TargetMode") != "External"
        }

    def numbers(self) -> dict[tuple[str, str], str]:
        """(numId, niveau) -> « bullet » ou un format numéroté."""
        root = self.xml("word/numbering.xml")
        if root is None:
            return {}
        formats: dict[tuple[str, str], str] = {}
        for abstract in root.iter(f"{W}abstractNum"):
            for lvl in abstract.iter(f"{W}lvl"):
                node = lvl.find(f"{W}numFmt")
                formats[(abstract.get(f"{W}abstractNumId", ""), lvl.get(f"{W}ilvl", "0"))] = (
                    node.get(f"{W}val", "") if node is not None else ""
                )
        out: dict[tuple[str, str], str] = {}
        for num in root.iter(f"{W}num"):
            ref = num.find(f"{W}abstractNumId")
            if ref is None:
                continue
            for (abstract_id, depth), kind in formats.items():
                if abstract_id == ref.get(f"{W}val"):
                    out[(num.get(f"{W}numId", ""), depth)] = kind
        return out

    def image(self, node: ElementTree.Element) -> Block | None:
        link = node.get(f"{R}embed") or node.get(f"{R}id") or ""
        target = self.links.get(link)
        if not target:
            return None
        name = posixpath.normpath(posixpath.join("word", target))
        if not name.startswith("word/media/"):
            return None
        try:
            if self.archive.getinfo(name).file_size > MAX_IMAGE_SOURCE:
                return None
            index = self.pictures.add(self.archive.read(name))
        except KeyError:
            return None
        return picture_block(index) if index is not None else None

    def inline(
        self, node: ElementTree.Element, segments: list[tuple[str, bool, bool]], found: list[Block]
    ) -> list[str]:
        """Passages d'un paragraphe dans l'ordre : texte, équations, images. Rend les équations."""
        maths: list[str] = []
        for child in node:
            if child.tag == f"{W}r":
                properties = child.find(f"{W}rPr")
                text = ""
                for part in child.iter():
                    if part.tag == f"{W}t":
                        text += part.text or ""
                    elif part.tag == f"{W}tab":
                        text += " "
                    elif part.tag == f"{W}br":
                        text += "\n"
                    elif part.tag in (f"{A}blip", f"{V}imagedata"):
                        picture = self.image(part)
                        if picture is not None:
                            found.append(picture)
                segments.append((esc(clean(text)), on(properties, "b"), on(properties, "i")))
            elif child.tag in (f"{M}oMath", f"{M}oMathPara"):
                equations = [child] if child.tag == f"{M}oMath" else child.findall(f"{M}oMath")
                for equation in equations:
                    latex = to_latex(equation)
                    if latex:
                        maths.append(latex)
                        segments.append((f"${latex}$", False, False))
            elif child.tag == f"{W}sdt":
                content = child.find(f"{W}sdtContent")
                if content is not None:
                    maths += self.inline(content, segments, found)
            elif child.tag in (f"{W}hyperlink", f"{W}smartTag", f"{W}ins", f"{W}fldSimple"):
                maths += self.inline(child, segments, found)
        return maths

    def paragraph(self, node: ElementTree.Element) -> list[Block]:
        segments: list[tuple[str, bool, bool]] = []
        images: list[Block] = []
        maths = self.inline(node, segments, images)
        raw = "".join(text for text, _, _ in segments).strip()
        style = node.find(f"{W}pPr/{W}pStyle")
        name = (style.get(f"{W}val") or "") if style is not None else ""
        heading = re.fullmatch(r"(?:heading|titre|title)\s*(\d?)", name, re.IGNORECASE)
        numbering = node.find(f"{W}pPr/{W}numPr")
        blocks: list[Block] = []
        only_equations = bool(maths) and raw == "".join(f"${m}$" for m in maths)
        if raw and heading:
            blocks.append(Block(raw, int(heading.group(1) or 1)))
        elif only_equations and numbering is None:
            blocks += [Block(f"$${latex}$$") for latex in maths]  # équation seule : en bloc
        elif raw:
            text = marked(segments).strip()
            if numbering is not None:
                num = numbering.find(f"{W}numId")
                level = numbering.find(f"{W}ilvl")
                fmt = self.numbering.get(
                    (
                        num.get(f"{W}val", "") if num is not None else "",
                        level.get(f"{W}val", "0") if level is not None else "0",
                    ),
                    "bullet",
                )
                text = ("- " if fmt in ("bullet", "") else "1. ") + text
            blocks.append(Block(text))
        return blocks + images

    def table(self, node: ElementTree.Element) -> list[Block]:
        rows = []
        for row in node.iter(f"{W}tr"):
            cells = []
            for cell in row.findall(f"{W}tc"):
                parts: list[str] = []
                for p in cell.iter(f"{W}p"):
                    segments: list[tuple[str, bool, bool]] = []
                    self.inline(p, segments, [])
                    parts.append("".join(text for text, _, _ in segments).strip())
                cells.append(" ".join(parts).replace("|", "/").strip())
            if any(cells):
                rows.append("| " + " | ".join(cells) + " |")
        return [Block("\n".join(rows))] if rows else []

    def body(self, parent: ElementTree.Element) -> list[Block]:
        blocks: list[Block] = []
        for child in parent:
            if child.tag == f"{W}p":
                blocks += self.paragraph(child)
            elif child.tag == f"{W}tbl":
                blocks += self.table(child)
            elif child.tag == f"{W}sdt":
                content = child.find(f"{W}sdtContent")
                if content is not None:
                    blocks += self.body(content)
        return blocks


def from_docx(data: bytes) -> Document:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            if sum(item.file_size for item in archive.infolist()) > MAX_DOCX_UNPACKED:
                raise ApiError(413, "file_too_large", "The file is too large")
            word = Word(archive)
            root = word.xml("word/document.xml")
            body = root.find(f"{W}body") if root is not None else None
            if body is None:
                raise unreadable()
            return Document(word.body(body), word.pictures.items)
    except (zipfile.BadZipFile, ValueError) as error:
        raise unreadable() from error


def from_doc(data: bytes) -> Document:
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
    return Document(plain_blocks(clean(done.stdout.decode("utf-8", "replace")).split("\n")))


def read(data: bytes) -> Document:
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


def size(text: str) -> int:
    """Longueur d'un texte ; une image compte IMAGE_WEIGHT (sa ligne s'allonge au stockage)."""
    return len(text) + sum(IMAGE_WEIGHT - len(m.group()) for m in IMAGE_LINE.finditer(text))


def chunks(
    text: str, title: str, limit: int = LESSON_LIMIT, target: int = LESSON_CHARS
) -> list[tuple[str, str]]:
    """Coupe un texte trop long en parties de taille raisonnable, à la fin d'un paragraphe."""
    if size(text) <= limit:
        return [(title, text)]
    parts, current = [], ""
    for paragraph in text.split("\n\n"):
        while len(paragraph) > limit:  # un paragraphe démesuré : coupe sèche
            parts.append(paragraph[:target])
            paragraph = paragraph[target:]
        if current and size(current) + size(paragraph) > target:
            parts.append(current)
            current = ""
        current = f"{current}\n\n{paragraph}" if current else paragraph
    if current:
        parts.append(current)
    return [
        (title if i == 0 else f"{title} ({i + 1})", part.strip()) for i, part in enumerate(parts)
    ]


def page_lessons(blocks: list[Block], title: str) -> list[tuple[str, str]]:
    """Les pages en image, par leçons de quelques pages ; une seule leçon si le cours est court."""
    groups = [blocks[i : i + PAGES_PER_LESSON] for i in range(0, len(blocks), PAGES_PER_LESSON)]
    return [
        (title if len(groups) == 1 else f"{title} ({n})", "\n\n".join(b.text for b in group))
        for n, group in enumerate(groups, start=1)
    ]


def short(text: str, limit: int = 120) -> str:
    one = " ".join(text.split())
    return one if len(one) <= limit else one[: limit - 1].rstrip() + "…"


def render(block: Block, cut: int | None) -> str:
    """Le texte balisé d'un bloc ; un titre qui ne découpe pas reste un intertitre."""
    if block.level is None:
        return block.text
    return ("## " if cut is None or block.level <= cut + 1 else "### ") + block.text


def item(text: str) -> bool:
    return text.startswith(("- ", "1. "))


def weave(parts: list[str]) -> str:
    """Joint les blocs ; les éléments d'une même liste restent collés."""
    out = ""
    for part in parts:
        if out:
            out += "\n" if item(part) and item(out.rsplit("\n", 1)[-1]) else "\n\n"
        out += part
    return out


def to_lessons(
    blocks: list[Block], language: str = "fr", limit: int = LESSON_LIMIT, fallback: str = ""
) -> tuple[list[tuple[str, str]], bool]:
    """Les leçons (titre, texte balisé) et un drapeau : le document a été tronqué.

    `limit` : taille maximale d'une partie (celle d'une question d'examen est plus petite) ;
    `fallback` : titre d'une leçon que le document ne titre pas (sinon « Partie 1 »)."""
    target = min(LESSON_CHARS, limit)

    def chunks_of(text: str, title: str) -> list[tuple[str, str]]:
        return chunks(text, title, limit, target)

    levels = sorted({b.level for b in blocks if b.level is not None})
    # Le niveau de titre qui découpe : le plus haut qui revient au moins deux fois.
    cut = next((lv for lv in levels if sum(b.level == lv for b in blocks) >= 2), None)
    lessons: list[tuple[str, str]] = []
    if cut is None:
        first = plain(blocks[0].text)
        titled = len(blocks) > 1 and len(first) <= 90 and not blocks[0].text.startswith("![")
        body = weave([render(b, cut) for b in (blocks[1:] if titled else blocks)])
        lessons = chunks_of(
            body, short(first, 80) if titled else (fallback or f"{PART[language]} 1")
        )
    else:
        title = ""
        section: list[str] = []
        for block in blocks:
            if block.level == cut:
                if title or section:
                    lessons += chunks_of(weave(section), title or INTRO[language])
                title, section = short(plain(block.text), 150), []
            else:
                section.append(render(block, cut))
        lessons += chunks_of(weave(section), title or INTRO[language])
    kept = [
        (t if len(t) >= 3 else PART[language], c)
        for t, c in lessons
        if len(c.strip()) >= 20 or IMAGE_LINE.search(c)
    ]
    return kept[:MAX_LESSONS], len(kept) > MAX_LESSONS or sum(
        len(b.text) for b in blocks
    ) > MAX_TEXT
