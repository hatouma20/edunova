"""Réponse HTTP d'un PDF stocké : à lire dans le navigateur (`inline`) ou à télécharger."""

from urllib.parse import quote

from fastapi import Response


def pdf_response(data: bytes, filename: str, *, view: bool) -> Response:
    disposition = "inline" if view else "attachment"
    return Response(
        data,
        media_type="application/pdf",
        headers={
            "Content-Disposition": (
                f'{disposition}; filename="document.pdf"; '
                f"filename*=UTF-8''{quote(filename, safe='')}"
            ),
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )
