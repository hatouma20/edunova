"""Import fidèle d'un PDF : le texte sûr reste du texte, tout le reste reste exact, en image.

Un PDF de cours mêle du texte, des formules et des schémas. Lire seulement le texte perd les
formules et les figures (souvent des tracés, pas des images) et mélange l'arabe. Ici chaque page
est d'abord dessinée, puis coupée en lignes d'après l'encre. Une ligne ne devient du texte
modifiable que si on peut s'y fier :

- des lettres lisibles, sans symbole perdu (police de formules, glyphes privés) ;
- écrite de gauche à droite (l'extraction de l'arabe change l'ordre et même des lettres) ;
- dont toute l'encre est couverte par des caractères du texte (sinon : un schéma, un trait, un
  mot dessiné en image dans le PDF) ;
- sans fraction empilée, tableau ou image derrière.

Toute autre ligne est reprise telle quelle, en image découpée sur la page : le contenu du PDF
reste donc exact, et l'enseignant peut écrire entre les images.
"""

import hashlib
import io
import re
import unicodedata
from dataclasses import dataclass

import pypdfium2
import pypdfium2.raw as pdfium_c
from PIL import Image, ImageChops

from app.modules.courses.importer import (
    MAX_IMAGE_BYTES,
    MAX_PAGE_IMAGES,
    MAX_TEXT,
    PAGE_WIDTH,
    Block,
    Document,
    Picture,
    clean,
    jpeg,
    plain_blocks,
    unreadable,
)

MAX_CROPS = 200  # morceaux d'image gardés pour un document
INK = 170  # en dessous (sur 255) : de l'encre
LINE_GAP = 4  # lignes vides qui séparent deux bandes de texte
SPECK = 12  # moins d'encre (en pixels) : un point, un reste de trait
COVERED = 0.92  # part de l'encre qui doit tomber sous des caractères du texte
LABEL = 4  # une bande de moins de caractères collée à une image est une étiquette
RULE_HEIGHT = 6  # un trait horizontal est plus fin que cela
PARAGRAPH_GAP = 14  # un blanc plus haut sépare deux paragraphes
CROP_PAD = 3
CROP_MARGIN = 10
MAX_CROP_HEIGHT = 1500
EDGE = 0.12  # bandes du haut et du bas de la page : en-têtes, pieds de page
RTL = re.compile("[\u0590-\u08ff\ufb1d-\ufdff\ufe70-\ufeff]")
UNSAFE_CATEGORIES = {"Co", "Cn", "Cs", "Cc", "Cf"}


@dataclass
class Char:
    text: str
    left: float
    top: float
    right: float
    bottom: float

    @property
    def middle(self) -> float:
        return (self.top + self.bottom) / 2


@dataclass
class Band:
    top: int
    bottom: int
    chars: list[Char]
    kind: str = "image"  # text | image | rule

    @property
    def height(self) -> int:
        return self.bottom - self.top + 1


@dataclass
class Item:
    """Ce qui sort d'une page : une ligne de texte, un blanc, ou un morceau d'image."""

    kind: str  # text | gap | crop
    text: str = ""
    key: str = ""  # empreinte du morceau d'image
    edge: bool = False  # morceau d'un seul bandeau, en haut ou en bas de la page


def row_bands(ink: Image.Image) -> list[tuple[int, int]]:
    """Bandes de lignes contenant de l'encre, séparées par au moins LINE_GAP lignes vides."""
    width, height = ink.size
    profile = ink.resize((1, height), Image.Resampling.BOX).tobytes()
    bands: list[tuple[int, int]] = []
    start = last = -1
    for y, value in enumerate(profile):
        if value:
            if start < 0:
                start = y
            last = y
        elif start >= 0 and y - last >= LINE_GAP:
            bands.append((start, last))
            start = -1
    if start >= 0:
        bands.append((start, last))
    kept = []
    for top, bottom in bands:
        count = sum(ink.crop((0, top, width, bottom + 1)).histogram()[255:])
        if bottom - top >= 3 or count >= SPECK:
            kept.append((top, bottom))
    return kept


def page_chars(page: pypdfium2.PdfPage, scale: float) -> list[Char]:
    """Les caractères visibles de la page, avec leur boîte en pixels."""
    textpage = page.get_textpage()
    count = textpage.count_chars()
    whole = textpage.get_text_range()
    height = page.get_height()
    chars = []
    for index in range(count):
        letter = whole[index] if len(whole) == count else textpage.get_text_range(index, 1)
        if letter in "\r\n\t\x00":
            continue
        left, bottom, right, top = textpage.get_charbox(index)
        chars.append(
            Char(
                letter,
                left * scale,
                (height - top) * scale,
                right * scale,
                (height - bottom) * scale,
            )
        )
    return chars


def page_shapes(
    page: pypdfium2.PdfPage, scale: float
) -> tuple[list[tuple[float, float, float, float]], ...]:
    """Boîtes (gauche, haut, droite, bas) des images et fonds, puis des traits verticaux."""
    height = page.get_height()
    pictures, verticals = [], []
    kinds = [pdfium_c.FPDF_PAGEOBJ_IMAGE, pdfium_c.FPDF_PAGEOBJ_SHADING, pdfium_c.FPDF_PAGEOBJ_PATH]
    for obj in page.get_objects(filter=kinds, max_depth=3):
        left, bottom, right, top = obj.get_bounds()
        box = (left * scale, (height - top) * scale, right * scale, (height - bottom) * scale)
        if obj.type == pdfium_c.FPDF_PAGEOBJ_PATH:
            if box[2] - box[0] <= 3 and box[3] - box[1] >= 10:
                verticals.append(box)
        elif box[2] - box[0] >= 6 and box[3] - box[1] >= 6:
            pictures.append(box)
    return pictures, verticals


def stacked(chars: list[Char]) -> bool:
    """Deux caractères l'un au-dessus de l'autre (fraction, racine) : pas du texte courant."""
    ordered = sorted(chars, key=lambda c: c.left)
    for i, a in enumerate(ordered):
        for b in ordered[i + 1 :]:
            if b.left >= a.right:
                break
            overlap = min(a.right, b.right) - max(a.left, b.left)
            narrow = min(a.right - a.left, b.right - b.left)
            tall = min(a.bottom - a.top, b.bottom - b.top)
            if narrow > 0 and overlap > 0.4 * narrow and abs(a.middle - b.middle) > 0.7 * tall:
                return True
    return False


def readable(chars: list[Char]) -> bool:
    text = "".join(c.text for c in chars)
    if RTL.search(text) or "\ufffd" in text:
        return False
    return not any(unicodedata.category(letter) in UNSAFE_CATEGORIES for letter in text)


def covered(ink: Image.Image, band: Band) -> float:
    """Part de l'encre de la bande qui tombe sous un caractère du texte."""
    width = ink.size[0]
    columns = ink.crop((0, band.top, width, band.bottom + 1)).resize(
        (width, 1), Image.Resampling.BOX
    )
    inked = columns.tobytes()
    under = bytearray(width)
    for c in band.chars:
        for x in range(max(0, int(c.left) - 1), min(width, int(c.right) + 2)):
            under[x] = 1
    total = sum(1 for v in inked if v)
    return sum(1 for x in range(width) if inked[x] and under[x]) / total if total else 1.0


def classify(
    ink: Image.Image,
    bands: list[Band],
    pictures: list[tuple[float, float, float, float]],
    verticals: list[tuple[float, float, float, float]],
) -> None:
    """Dit pour chaque bande : texte sûr, image à garder, ou simple trait."""
    for band in bands:
        if not band.chars:
            band.kind = "rule" if band.height <= RULE_HEIGHT else "image"
            continue
        behind = any(p[3] > band.top and p[1] < band.bottom for p in pictures)
        boxed = any(band.top <= (v[1] + v[3]) / 2 <= band.bottom for v in verticals)
        trusted = (
            readable(band.chars)
            and not behind
            and not boxed
            and not stacked(band.chars)
            and covered(ink, band) >= COVERED
        )
        band.kind = "text" if trusted else "image"
    # Une étiquette de figure (A, G, y…) tombe dans sa propre bande : elle suit l'image voisine.
    for _ in range(2):
        for i, band in enumerate(bands):
            near = [bands[j] for j in (i - 1, i + 1) if 0 <= j < len(bands)]
            label = band.kind == "text" and sum(1 for c in band.chars if c.text.strip()) < LABEL
            if label and any(n.kind == "image" for n in near):
                band.kind = "image"


def encode_crop(image: Image.Image) -> Picture | None:
    """PNG en niveaux de gris pour un trait net quand la page est sans couleur, JPEG sinon."""
    red, green, blue = image.split()
    grey = all(
        max(i for i, n in enumerate(ImageChops.difference(a, b).histogram()) if n) <= 12
        for a, b in ((red, green), (green, blue))
    )
    if grey:
        out = io.BytesIO()
        image.convert("L").save(out, "PNG", optimize=True)
        if out.tell() <= MAX_IMAGE_BYTES:
            return Picture(out.getvalue(), "image/png")
    return jpeg(image)


def zone_of(band: Band, bands: list[Band], height: int) -> str:
    """Première bande en haut ou dernière en bas de la page (en-tête, pied de page) : à part."""
    if band is bands[0] and band.bottom < height * EDGE:
        return "top"
    return "bottom" if band is bands[-1] and band.top > height * (1 - EDGE) else "body"


def groups(bands: list[Band], height: int) -> list[list[Band]]:
    """Les bandes d'image qui se suivent, sans texte entre elles, coupées si trop hautes.

    Un trait seul entre deux textes est un décor, on ne le garde pas ; collé à une image, il en
    fait partie."""
    runs: list[list[Band]] = []
    current: list[Band] = []
    for i, band in enumerate(bands):
        near = [bands[j] for j in (i - 1, i + 1) if 0 <= j < len(bands)]
        keep = band.kind == "image" or (
            band.kind == "rule" and any(n.kind == "image" for n in near)
        )
        if keep:
            current.append(band)
        elif current:
            runs.append(current)
            current = []
    if current:
        runs.append(current)
    cut: list[list[Band]] = []
    for run in runs:
        piece: list[Band] = []
        for band in run:
            if piece and (
                band.bottom - piece[0].top > MAX_CROP_HEIGHT
                or zone_of(band, bands, height) != "body"
                or zone_of(piece[-1], bands, height) != "body"
            ):
                cut.append(piece)
                piece = []
            piece.append(band)
        cut.append(piece)
    return cut


def page_items(
    shot: Image.Image, page: pypdfium2.PdfPage, scale: float, crops: dict[str, Picture]
) -> list[Item]:
    ink = shot.convert("L").point(lambda v: 255 if v < INK else 0)
    width, height = shot.size
    chars = page_chars(page, scale)
    bands = [Band(top, bottom, []) for top, bottom in row_bands(ink)]
    for c in chars:
        owner = next((b for b in bands if b.top - 2 <= c.middle <= b.bottom + 2), None)
        if owner is not None:
            owner.chars.append(c)
    pictures, verticals = page_shapes(page, scale)
    classify(ink, bands, pictures, verticals)
    pieces = {id(run[0]): run for run in groups(bands, height)}
    members = {id(b) for run in pieces.values() for b in run}
    items: list[Item] = []
    last: Band | None = None
    for band in bands:
        if id(band) in pieces:
            run = pieces[id(band)]
            top, bottom = max(0, run[0].top - CROP_PAD), min(height, run[-1].bottom + 1 + CROP_PAD)
            box = ink.crop((0, top, width, bottom)).getbbox()
            left, right = (box[0], box[2]) if box else (0, width)
            crop = shot.crop(
                (max(0, left - CROP_MARGIN), top, min(width, right + CROP_MARGIN), bottom)
            )
            picture = encode_crop(crop)
            if picture is None:
                raise unreadable()
            key = hashlib.sha1(picture.data, usedforsecurity=False).hexdigest()
            crops.setdefault(key, picture)
            edge = len(run) == 1 and zone_of(run[0], bands, height) != "body"
            items.append(Item("crop", key=key, edge=edge))
            last = run[-1]
        elif id(band) in members:
            continue
        elif band.kind == "text":
            if last is not None and band.top - last.bottom > PARAGRAPH_GAP:
                items.append(Item("gap"))
            items.append(Item("text", text=" ".join("".join(c.text for c in band.chars).split())))
            last = band
        else:
            last = band
    return items


def pdf_faithful(data: bytes) -> tuple[Document, bool]:
    """Le PDF, texte sûr en texte et le reste en image exacte. Le drapeau dit : document coupé."""
    try:
        document = pypdfium2.PdfDocument(data)
    except (pypdfium2.PdfiumError, ValueError) as error:
        raise unreadable() from error
    crops: dict[str, Picture] = {}
    pages: list[list[Item]] = []
    truncated = False
    try:
        total = len(document)
        truncated = total > MAX_PAGE_IMAGES
        for index in range(min(total, MAX_PAGE_IMAGES)):
            page = document[index]
            scale = PAGE_WIDTH / (page.get_width() or 595)
            shot = page.render(scale=scale).to_pil().convert("RGB")
            pages.append(page_items(shot, page, scale, crops))
            if len(crops) > MAX_CROPS or sum(len(i.text) for p in pages for i in p) > MAX_TEXT:
                truncated = True
                break
    except (pypdfium2.PdfiumError, ValueError, OSError, MemoryError) as error:
        raise unreadable() from error
    finally:
        document.close()
    return assemble(pages, crops), truncated


def assemble(pages: list[list[Item]], crops: dict[str, Picture]) -> Document:
    """Un logo ou un filigrane qui revient en haut ou en bas de plusieurs pages est un décor."""
    seen: dict[str, int] = {}
    for items in pages:
        for key in {i.key for i in items if i.kind == "crop" and i.edge}:
            seen[key] = seen.get(key, 0) + 1
    order: list[str] = []
    lines: list[str] = []
    for items in pages:
        for item in items:
            if item.kind == "text":
                lines.append(item.text)
            elif item.kind == "gap":
                lines.append("")
            elif not (item.edge and len(pages) >= 3 and seen.get(item.key, 0) >= 3):
                if item.key not in order:
                    order.append(item.key)
                lines += ["", f"![](img:{order.index(item.key)})", ""]
        lines.append("")
    blocks: list[Block] = plain_blocks(clean("\n".join(lines)).split("\n"))
    return Document(blocks, [crops[key] for key in order])
