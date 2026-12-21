"""Liens de visio signés pour un Jitsi hébergé par nos soins (authentification par jeton).

Sans `jitsi_jwt_secret`, ou pour un lien qui ne pointe pas vers `meeting_base_url` (salle fournie
par l'enseignant, `meet.jit.si`…), le lien reste tel quel. Sinon on y ajoute `?jwt=` : seul un jeton
signé par EduNova ouvre une salle du serveur, et l'enseignant y est modérateur (seul à enregistrer).
"""

import base64
import hashlib
import hmac
import json
import time
from typing import Any

from sqlalchemy.orm import Session

TOKEN_LIFETIME_SECONDS = 8 * 3600


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def make_token(
    *, app_id: str, secret: str, domain: str, room: str, name: str, moderator: bool
) -> str:
    """Jeton HS256 au format attendu par le module « token » de Prosody (Jitsi)."""
    claims: dict[str, Any] = {
        "iss": app_id,
        "aud": app_id,
        "sub": domain,
        "room": room,
        "exp": int(time.time()) + TOKEN_LIFETIME_SECONDS,
        "context": {
            "user": {
                "name": name,
                "moderator": moderator,
                "affiliation": "owner" if moderator else "member",
            },
        },
    }
    head = _b64(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode())
    body = _b64(json.dumps(claims, separators=(",", ":"), ensure_ascii=False).encode())
    signature = hmac.new(secret.encode(), f"{head}.{body}".encode(), hashlib.sha256).digest()
    return f"{head}.{body}.{_b64(signature)}"


def signed(db: Session, url: str | None, *, name: str, moderator: bool) -> str | None:
    """`url` avec le jeton de cette personne, si la visio de la plateforme l'exige."""
    settings = db.info.get("settings")
    if not url or settings is None or not settings.jitsi_jwt_secret:
        return url
    base = settings.meeting_base_url.rstrip("/") + "/"
    if not url.startswith(base) or "?" in url:
        return url
    room = url[len(base) :].strip("/").lower()
    token = make_token(
        app_id=settings.jitsi_jwt_app_id,
        secret=settings.jitsi_jwt_secret,
        domain=settings.jitsi_xmpp_domain,
        room=room,
        name=name,
        moderator=moderator,
    )
    return f"{url}?jwt={token}"
