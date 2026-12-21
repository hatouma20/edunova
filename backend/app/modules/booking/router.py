import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.core.errors import ApiError
from app.modules.booking import service
from app.modules.booking.models import ACTIVE_STATUSES, Booking, Review, TeacherSlot
from app.modules.booking.schemas import (
    BookingIn,
    BookingOut,
    LessonReviewIn,
    MeetingIn,
    RescheduleIn,
    SeriesOut,
    SlotEdit,
    SlotIn,
    SlotOut,
    SlotSeriesIn,
)
from app.modules.notifications.service import notify
from app.modules.teachers.models import TeacherProfile
from app.modules.users.deps import CurrentUser, Db, require_role
from app.modules.users.models import User

router = APIRouter(tags=["booking"])
Teacher = Annotated[User, Depends(require_role("teacher"))]


def adult_age(request: Request) -> int:
    return int(request.app.state.settings.adult_age)


def upcoming(db: Db, teacher_id: uuid.UUID, own: bool = False) -> list[SlotOut]:
    """Les créneaux à venir. L'enseignant voit aussi celui qui est en cours (son lien, son
    annulation) : sinon il disparaîtrait de sa liste tout en bloquant l'horaire."""
    now = datetime.now(UTC)
    slots = db.scalars(
        select(TeacherSlot)
        .where(
            TeacherSlot.teacher_id == teacher_id,
            TeacherSlot.cancelled_at.is_(None),
            (TeacherSlot.ends_at > now) if own else (TeacherSlot.starts_at > now),
        )
        .order_by(TeacherSlot.starts_at)
        .limit(100)
    )
    return [service.slot_out(db, slot, own=own) for slot in slots]


@router.get("/teachers/{teacher_id}/slots")
def teacher_availability(teacher_id: uuid.UUID, db: Db) -> list[SlotOut]:
    profile = db.get(TeacherProfile, teacher_id)
    if not profile or profile.status != "approved":
        raise service.NOT_FOUND
    return upcoming(db, teacher_id)


@router.get("/teacher/slots")
def my_slots(teacher: Teacher, db: Db) -> list[SlotOut]:
    return upcoming(db, teacher.id, own=True)


@router.post("/teacher/slots", status_code=201)
def create_slot(body: SlotIn, teacher: Teacher, request: Request, db: Db) -> SlotOut:
    profile = db.get(TeacherProfile, teacher.id)
    if not profile or profile.status != "approved":
        raise ApiError(403, "profile_not_approved", "Your profile must be approved first")
    if body.starts_at <= datetime.now(UTC):
        raise ApiError(422, "slot_in_the_past", "A slot must start in the future")
    slot = TeacherSlot(teacher_id=teacher.id, **body.model_dump())
    if slot.mode == "online":  # la salle est prête dès la création du créneau
        slot.meeting_url = service.new_meeting_link(request.app.state.settings.meeting_base_url)
    db.add(slot)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ApiError(409, "slot_overlap", "This slot overlaps another one") from exc
    return service.slot_out(db, slot, own=True)


@router.post("/teacher/slots/series", status_code=201)
def create_series(body: SlotSeriesIn, teacher: Teacher, request: Request, db: Db) -> SeriesOut:
    """Répète un créneau chaque semaine. Une semaine déjà occupée est ignorée, pas bloquante."""
    profile = db.get(TeacherProfile, teacher.id)
    if not profile or profile.status != "approved":
        raise ApiError(403, "profile_not_approved", "Your profile must be approved first")
    if body.starts_at <= datetime.now(UTC):
        raise ApiError(422, "slot_in_the_past", "A slot must start in the future")
    base = body.model_dump(exclude={"weeks"})
    base_url = request.app.state.settings.meeting_base_url
    created: list[TeacherSlot] = []
    skipped: list[datetime] = []
    for week in range(body.weeks):
        shift = timedelta(weeks=week)
        slot = TeacherSlot(
            teacher_id=teacher.id,
            **{**base, "starts_at": body.starts_at + shift, "ends_at": body.ends_at + shift},
        )
        if slot.mode == "online":  # une salle à elle pour chaque séance
            slot.meeting_url = service.new_meeting_link(base_url)
        try:
            with db.begin_nested():
                db.add(slot)
                db.flush()
        except IntegrityError:
            skipped.append(slot.starts_at)
            continue
        created.append(slot)
    if not created:
        db.rollback()
        raise ApiError(409, "slot_overlap", "This slot overlaps another one")
    db.commit()
    return SeriesOut(
        created=[service.slot_out(db, slot, own=True) for slot in created], skipped=skipped
    )


@router.delete("/teacher/slots/{slot_id}", status_code=204)
def cancel_slot(slot_id: uuid.UUID, teacher: Teacher, db: Db) -> None:
    slot = db.scalar(
        select(TeacherSlot)
        .where(TeacherSlot.id == slot_id, TeacherSlot.teacher_id == teacher.id)
        .with_for_update()
    )
    if slot is None or slot.cancelled_at or slot.ends_at <= datetime.now(UTC):
        raise service.NOT_FOUND  # seule une séance terminée ne s'annule plus
    slot.cancelled_at = datetime.now(UTC)
    bookings = db.scalars(
        select(Booking).where(Booking.slot_id == slot.id, Booking.status.in_(ACTIVE_STATUSES))
    )
    for booking in bookings:
        booking.status = "cancelled"
        family = service.family_of(db, booking.student_id)
        notify(db, family, "booking_cancelled", at=service.iso(slot))
    db.commit()


@router.put("/teacher/slots/{slot_id}/meeting")
def set_meeting(slot_id: uuid.UUID, body: MeetingIn, teacher: Teacher, db: Db) -> SlotOut:
    """Remplace la salle automatique par le lien d'un autre outil de visio (sans enregistrement)."""
    slot = db.scalar(
        select(TeacherSlot)
        .where(TeacherSlot.id == slot_id, TeacherSlot.teacher_id == teacher.id)
        .with_for_update()
    )
    if slot is None or slot.cancelled_at:
        raise service.NOT_FOUND
    if body.meeting_url and slot.mode != "online":
        raise ApiError(422, "slot_not_online", "Only an online lesson has a meeting link")
    if body.meeting_url and slot.ends_at <= datetime.now(UTC):
        raise ApiError(409, "lesson_over", "This lesson is over")
    if body.meeting_url != slot.meeting_url:
        slot.meeting_url = body.meeting_url
        if body.meeting_url:
            confirmed = db.scalars(
                select(Booking.student_id).where(
                    Booking.slot_id == slot.id, Booking.status == "confirmed"
                )
            ).all()
            family = {p for student in confirmed for p in service.family_of(db, student)}
            notify(db, family, "meeting_link", at=service.iso(slot))
    db.commit()
    return service.slot_out(db, slot, own=True)


@router.patch("/teacher/slots/{slot_id}")
def edit_slot(slot_id: uuid.UUID, body: SlotEdit, teacher: Teacher, db: Db) -> SlotOut:
    """Change l'horaire ou le nombre de places d'un créneau à venir ; les inscrits sont prévenus."""
    slot = db.scalar(
        select(TeacherSlot)
        .where(TeacherSlot.id == slot_id, TeacherSlot.teacher_id == teacher.id)
        .with_for_update()
    )
    now = datetime.now(UTC)
    if slot is None or slot.cancelled_at or slot.starts_at <= now:
        raise service.NOT_FOUND
    if body.starts_at <= now:
        raise ApiError(422, "slot_in_the_past", "A slot must start in the future")
    if body.capacity < service.taken_places(db, slot.id):
        raise ApiError(409, "capacity_below_bookings", "More students are already booked")
    moved = (body.starts_at, body.ends_at) != (slot.starts_at, slot.ends_at)
    slot.starts_at, slot.ends_at, slot.capacity = body.starts_at, body.ends_at, body.capacity
    try:
        db.flush()  # la base refuse ici un horaire qui chevauche un autre créneau
    except IntegrityError as exc:
        db.rollback()
        raise ApiError(409, "slot_overlap", "This slot overlaps another one") from exc
    if moved:
        booked = db.scalars(
            select(Booking.student_id).where(
                Booking.slot_id == slot.id, Booking.status.in_(ACTIVE_STATUSES)
            )
        ).all()
        family = {p for student in booked for p in service.family_of(db, student)}
        notify(db, family, "slot_changed", at=service.iso(slot))
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ApiError(409, "slot_overlap", "This slot overlaps another one") from exc
    return service.slot_out(db, slot, own=True)


def recording_response(request: Request, slot: TeacherSlot) -> FileResponse:
    if not slot.recording_file:
        raise service.NOT_FOUND
    path = Path(request.app.state.settings.recordings_dir) / slot.recording_file
    if not path.is_file():
        raise service.NOT_FOUND
    return FileResponse(
        path, media_type="video/mp4", headers={"Cache-Control": "private, no-store"}
    )


@router.get("/teacher/slots/{slot_id}/recording")
def teacher_recording(
    slot_id: uuid.UUID, teacher: Teacher, request: Request, db: Db
) -> FileResponse:
    slot = db.get(TeacherSlot, slot_id)
    if slot is None or slot.teacher_id != teacher.id:
        raise service.NOT_FOUND
    return recording_response(request, slot)


@router.delete("/teacher/slots/{slot_id}/recording", status_code=204)
def delete_recording(slot_id: uuid.UUID, teacher: Teacher, request: Request, db: Db) -> None:
    slot = db.scalar(
        select(TeacherSlot)
        .where(TeacherSlot.id == slot_id, TeacherSlot.teacher_id == teacher.id)
        .with_for_update()
    )
    if slot is None or not slot.recording_file:
        raise service.NOT_FOUND
    (Path(request.app.state.settings.recordings_dir) / slot.recording_file).unlink(missing_ok=True)
    slot.recording_file = slot.recording_size = None
    db.commit()


@router.get("/bookings/{booking_id}/recording")
def booking_recording(
    booking_id: uuid.UUID, user: CurrentUser, request: Request, db: Db
) -> FileResponse:
    """La vidéo d'une séance : l'enseignant, l'élève et ses parents (réservation confirmée)."""
    booking, slot = service.own_booking(db, user, booking_id)
    if user.role != "teacher" and (booking.status != "confirmed" or slot.cancelled_at):
        raise service.NOT_FOUND
    return recording_response(request, slot)


@router.post("/teacher/slots/{slot_id}/meeting/generate")
def generate_meeting(slot_id: uuid.UUID, teacher: Teacher, request: Request, db: Db) -> SlotOut:
    """Crée une nouvelle salle de visio pour la séance (la précédente n'est plus donnée)."""
    slot = db.scalar(
        select(TeacherSlot)
        .where(TeacherSlot.id == slot_id, TeacherSlot.teacher_id == teacher.id)
        .with_for_update()
    )
    if slot is None or slot.cancelled_at:
        raise service.NOT_FOUND
    if slot.mode != "online":
        raise ApiError(422, "slot_not_online", "Only an online lesson has a meeting link")
    if slot.ends_at <= datetime.now(UTC):
        raise ApiError(409, "lesson_over", "This lesson is over")
    slot.meeting_url = service.new_meeting_link(request.app.state.settings.meeting_base_url)
    confirmed = db.scalars(
        select(Booking.student_id).where(Booking.slot_id == slot.id, Booking.status == "confirmed")
    ).all()
    family = {person for student in confirmed for person in service.family_of(db, student)}
    notify(db, family, "meeting_link", at=service.iso(slot))
    db.commit()
    return service.slot_out(db, slot, own=True)


@router.get("/bookings")
def my_bookings(user: CurrentUser, db: Db) -> list[BookingOut]:
    return service.list_bookings(db, user)


@router.post("/bookings", status_code=201)
def book(body: BookingIn, user: CurrentUser, request: Request, db: Db) -> BookingOut:
    student = service.resolve_student(db, user, body.student_id, adult_age(request))
    booking = service.create_booking(db, student, body.slot_id)
    db.commit()
    return service.list_bookings(db, user, booking.id)[0]


@router.post("/bookings/{booking_id}/confirm")
def confirm(booking_id: uuid.UUID, teacher: Teacher, request: Request, db: Db) -> BookingOut:
    booking, slot = service.own_booking(db, teacher, booking_id)
    if booking.status != "pending" or slot.starts_at <= datetime.now(UTC):
        raise ApiError(409, "not_confirmable", "This booking cannot be confirmed")
    booking.status = "confirmed"
    if slot.mode == "online" and not slot.meeting_url:  # créneau d'avant les salles automatiques
        slot.meeting_url = service.new_meeting_link(request.app.state.settings.meeting_base_url)
    notify(db, service.family_of(db, booking.student_id), "booking_confirmed", at=service.iso(slot))
    db.commit()
    return service.list_bookings(db, teacher, booking_id)[0]


@router.post("/bookings/{booking_id}/cancel")
def cancel(booking_id: uuid.UUID, user: CurrentUser, request: Request, db: Db) -> BookingOut:
    booking, slot = service.own_booking(db, user, booking_id)
    if user.role != "teacher":
        service.resolve_student(db, user, booking.student_id, adult_age(request))
    service.cancel(db, user, booking, slot)
    db.commit()
    return service.list_bookings(db, user, booking_id)[0]


@router.post("/bookings/{booking_id}/reschedule", status_code=201)
def reschedule(
    booking_id: uuid.UUID, body: RescheduleIn, user: CurrentUser, request: Request, db: Db
) -> BookingOut:
    """Annulation et nouvelle réservation dans la même transaction."""
    booking, slot = service.own_booking(db, user, booking_id)
    student = service.resolve_student(db, user, booking.student_id, adult_age(request))
    target = db.get(TeacherSlot, body.slot_id)
    if target is None or target.teacher_id != slot.teacher_id:
        raise service.NOT_FOUND
    service.cancel(db, user, booking, slot)
    db.flush()
    created = service.create_booking(db, student, body.slot_id)
    db.commit()
    return service.list_bookings(db, user, created.id)[0]


@router.post("/bookings/{booking_id}/review", status_code=201)
def review(
    booking_id: uuid.UUID, body: LessonReviewIn, user: CurrentUser, request: Request, db: Db
) -> BookingOut:
    booking, slot = service.own_booking(db, user, booking_id)
    service.resolve_student(db, user, booking.student_id, adult_age(request))
    if booking.status != "confirmed" or slot.ends_at > datetime.now(UTC):
        raise ApiError(409, "not_reviewable", "Only finished lessons can be reviewed")
    db.add(Review(booking_id=booking.id, **body.model_dump()))
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ApiError(409, "already_reviewed", "This lesson was already reviewed") from exc
    return service.list_bookings(db, user, booking_id)[0]
