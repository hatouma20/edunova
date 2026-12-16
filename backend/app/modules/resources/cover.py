"""Couverture d'un livre ou d'un document : la première page du PDF, en petite image JPEG."""

import io

import pypdfium2 as pdfium

WIDTH = 480
# Un format de page absurde (affiche de plusieurs mètres) ne doit pas coûter de mémoire.
MAX_POINTS = 14_400
QUALITY = 80


def first_page_jpeg(data: bytes) -> bytes | None:
    """JPEG de la première page, ou None si le PDF est illisible, vide ou protégé."""
    try:
        document = pdfium.PdfDocument(data)
        try:
            if len(document) == 0:
                return None
            page = document[0]
            width, height = page.get_size()
            if not (0 < width <= MAX_POINTS and 0 < height <= MAX_POINTS):
                return None
            image = page.render(scale=WIDTH / width).to_pil().convert("RGB")
            out = io.BytesIO()
            image.save(out, "JPEG", quality=QUALITY, optimize=True)
            return out.getvalue()
        finally:
            document.close()
    except Exception:  # un PDF abîmé ou piégé reste un livre sans couverture, pas une erreur
        return None
