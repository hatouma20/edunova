"""Photo d'un enseignant : réencodée par le serveur, publique seulement avec un profil validé."""

import io
import uuid
import warnings
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response
from PIL import Image, ImageOps
from sqlalchemy import select

from app.core.errors import ApiError
from app.modules.teachers.models import TeacherPhoto, TeacherProfile
from app.modules.teachers.router import ProfileOut, Teacher, own_profile
from app.modules.users.deps import Db, current_auth
from app.modules.users.models import ADMIN_ROLES, User

MAX_SIZE = 5 * 1024 * 1024
# Une image très compressée peut occuper des gigaoctets une fois ouverte.
MAX_PIXELS = 40_000_000
MIN_SIDE = 200
SIDE = 512
FORMATS = {"image/jpeg": "JPEG", "image/png": "PNG", "image/webp": "WEBP"}

router = APIRouter(tags=["teachers"])


def invalid() -> ApiError:
    return ApiError(415, "not_an_image", "Only JPEG, PNG or WebP images are accepted")


def too_large() -> ApiError:
    return ApiError(413, "image_too_large", "The image is too large")


async def image_body(request: Request) -> bytes:
    """Lit le corps brut et s'arrête dès que la taille maximale est dépassée."""
    content_type = request.headers.get("content-type", "").split(";")[0].strip()
    if content_type not in FORMATS:
        raise invalid()
    data = bytearray()
    async for chunk in request.stream():
        data += chunk
        if len(data) > MAX_SIZE:
            raise too_large()
    return bytes(data)


def square_jpeg(data: bytes) -> bytes:
    """Carré centré, sans aucune métadonnée (position GPS, appareil, commentaire)."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", Image.DecompressionBombWarning)
            image = Image.open(io.BytesIO(data), formats=list(FORMATS.values()))
            if image.width * image.height > MAX_PIXELS:
                raise too_large()
            if min(image.size) < MIN_SIDE:
                raise ApiError(422, "image_too_small", "The image is too small")
            image.draft("RGB", (SIDE * 2, SIDE * 2))  # JPEG : décodage réduit
            upright = ImageOps.exif_transpose(image).convert("RGBA")
    except Image.DecompressionBombError as error:
        raise too_large() from error
    except (OSError, SyntaxError, ValueError) as error:
        raise invalid() from error
    flat = Image.new("RGB", upright.size, "white")  # la transparence devient blanche
    flat.paste(upright, mask=upright)
    result = ImageOps.fit(flat, (SIDE, SIDE))
    result.info = {}
    output = io.BytesIO()
    result.save(output, "JPEG", quality=85)
    return output.getvalue()


@router.post("/teacher/profile/photo")
def save_photo(
    teacher: Teacher,  # avant le corps : un inconnu ne doit rien pouvoir envoyer
    data: Annotated[bytes, Depends(image_body)],
    db: Db,
) -> ProfileOut:
    # Verrou sur l'enseignant : deux envois simultanés ne se télescopent pas.
    db.execute(select(User.id).where(User.id == teacher.id).with_for_update())
    profile = db.get(TeacherProfile, teacher.id)
    if profile is None:
        raise ApiError(409, "profile_required", "Save your profile first")
    photo = db.get(TeacherPhoto, teacher.id) or TeacherPhoto(user_id=teacher.id)
    photo.data = square_jpeg(data)
    photo.version = uuid.uuid4().hex[:12]
    db.add(photo)
    profile.status = "pending"  # un administrateur voit la photo avant le public
    db.commit()
    return own_profile(db, teacher.id)


@router.delete("/teacher/profile/photo", status_code=204)
def delete_photo(teacher: Teacher, db: Db) -> None:
    photo = db.get(TeacherPhoto, teacher.id)
    if photo:
        db.delete(photo)
        db.commit()


def may_preview(request: Request, db: Db, teacher_id: uuid.UUID) -> bool:
    """Avant validation, seuls l'enseignant et un administrateur voient la photo."""
    try:
        user = current_auth(request, db).user
    except ApiError:
        return False
    return user.id == teacher_id or user.role in ADMIN_ROLES


@router.get("/teachers/{teacher_id}/photo", response_class=Response)
def photo(teacher_id: uuid.UUID, request: Request, db: Db) -> Response:
    row = db.execute(
        select(TeacherPhoto.data, TeacherProfile.status, User.is_active)
        .join(TeacherProfile, TeacherProfile.user_id == TeacherPhoto.user_id)
        .join(User, User.id == TeacherPhoto.user_id)
        .where(TeacherPhoto.user_id == teacher_id)
    ).first()
    public = row is not None and row.status == "approved" and row.is_active
    if row is None or not (public or may_preview(request, db, teacher_id)):
        raise ApiError(404, "not_found", "Photo not found")
    return Response(
        row.data,
        media_type="image/jpeg",
        headers={"Cache-Control": "private, max-age=3600", "X-Content-Type-Options": "nosniff"},
    )
