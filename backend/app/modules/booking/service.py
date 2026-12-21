import secrets
import uuid
from datetime import UTC, datetime

from sqlalchemy import ColumnElement, func, or_, select
from sqlalchemy.orm import Session, aliased

from app.core import meeting
from app.core.errors import ApiError
from app.modules.booking.models import ACTIVE_STATUSES, Booking, Review, TeacherSlot
from app.modules.booking.schemas import BookingOut, SlotOut
from app.modules.notifications.service import notify
from app.modules.teachers.models import TeacherProfile
from app.modules.users.models import ParentLink, User
from app.modules.users.service import age_of

NOT_FOUND = ApiError(404, "not_found", "Not found")


def is_adult(user: User, adult_age: int) -> bool:
    return user.birth_date is not None and age_of(user.birth_date) >= adult_age


def resolve_student(db: Session, actor: User, student_id: uuid.UUID | None, adult_age: int) -> User:
    """Qui peut réserver : un élève majeur pour lui-même, un parent pour son enfant."""
    if actor.role == "student":
        if student_id not in (None, actor.id):
            raise NOT_FOUND
        if not is_adult(actor, adult_age):
            raise ApiError(403, "parent_required", "A parent must book for a minor")
        return actor
    if actor.role == "parent" and student_id:
        child = db.scalar(
            select(User)
            .join(ParentLink, ParentLink.child_id == User.id)
            .where(ParentLink.parent_id == actor.id, User.id == student_id, User.is_active)
        )
        if child:
            return child
        raise NOT_FOUND
    raise ApiError(403, "forbidden", "You are not allowed to do this")


def taken_places(db: Session, slot_id: uuid.UUID) -> int:
    query = select(func.count()).where(
        Booking.slot_id == slot_id, Booking.status.in_(ACTIVE_STATUSES)
    )
    return db.scalar(query) or 0


def new_meeting_link(base_url: str) -> str:
    """Une salle de visio neuve : son nom au hasard (80 bits) sert de secret, nul ne le devine."""
    return f"{base_url.rstrip('/')}/EduNova-{secrets.token_hex(10)}"


def slot_out(db: Session, slot: TeacherSlot, *, own: bool = False) -> SlotOut:
    """`own` : la liste de l'enseignant, seule à montrer les liens de séance."""
    owner = db.get(User, slot.teacher_id) if own and slot.meeting_url else None
    return SlotOut(
        meeting_url=(
            meeting.signed(
                db, slot.meeting_url, name=owner.full_name if owner else "", moderator=True
            )
            if own
            else None
        ),
        recording_url=f"/api/v1/teacher/slots/{slot.id}/recording"
        if own and slot.recording_file
        else None,
        id=slot.id,
        starts_at=slot.starts_at,
        ends_at=slot.ends_at,
        capacity=slot.capacity,
        remaining=max(slot.capacity - taken_places(db, slot.id), 0),
        mode=slot.mode,
    )


def create_booking(db: Session, student: User, slot_id: uuid.UUID) -> Booking:
    """Verrouille l'élève puis le créneau : les demandes simultanées se suivent."""
    db.execute(select(User.id).where(User.id == student.id).with_for_update())
    slot = db.scalar(select(TeacherSlot).where(TeacherSlot.id == slot_id).with_for_update())
    if slot is None or slot.cancelled_at or slot.starts_at <= datetime.now(UTC):
        raise NOT_FOUND
    profile = db.get(TeacherProfile, slot.teacher_id)
    teacher = db.get(User, slot.teacher_id)
    if not profile or profile.status != "approved" or not teacher or not teacher.is_active:
        raise NOT_FOUND
    overlapping = (
        db.execute(
            select(Booking.slot_id)
            .join(TeacherSlot, TeacherSlot.id == Booking.slot_id)
            .where(
                Booking.student_id == student.id,
                Booking.status.in_(ACTIVE_STATUSES),
                TeacherSlot.starts_at < slot.ends_at,
                TeacherSlot.ends_at > slot.starts_at,
            )
        )
        .scalars()
        .all()
    )
    if slot.id in overlapping:
        raise ApiError(409, "already_booked", "This lesson is already booked")
    if overlapping:
        raise ApiError(409, "student_busy", "The student already has a lesson at this time")
    if taken_places(db, slot.id) >= slot.capacity:
        raise ApiError(409, "slot_full", "No place left")
    booking = Booking(
        slot_id=slot.id,
        student_id=student.id,
        status="pending",
        price_millimes=profile.price_millimes,
    )
    db.add(booking)
    db.flush()
    notify(db, [slot.teacher_id], "booking_requested", student=student.full_name, at=iso(slot))
    return booking


def iso(slot: TeacherSlot) -> str:
    return slot.starts_at.astimezone(UTC).isoformat()


def family_of(db: Session, student_id: uuid.UUID) -> list[uuid.UUID]:
    parents = db.scalars(select(ParentLink.parent_id).where(ParentLink.child_id == student_id))
    return [student_id, *parents]


def visible_to(user: User) -> ColumnElement[bool]:
    """Filtre unique de propriété : tout accès à une réservation passe par lui."""
    if user.role == "teacher":
        return TeacherSlot.teacher_id == user.id
    children = select(ParentLink.child_id).where(ParentLink.parent_id == user.id)
    return or_(Booking.student_id == user.id, Booking.student_id.in_(children))


def list_bookings(db: Session, user: User, booking_id: uuid.UUID | None = None) -> list[BookingOut]:
    teacher, student = aliased(User), aliased(User)
    query = (
        select(Booking, TeacherSlot, teacher.full_name, student.full_name, Review.booking_id)
        .join(TeacherSlot, TeacherSlot.id == Booking.slot_id)
        .join(teacher, teacher.id == TeacherSlot.teacher_id)
        .join(student, student.id == Booking.student_id)
        .outerjoin(Review, Review.booking_id == Booking.id)
        .where(visible_to(user))
        .order_by(TeacherSlot.starts_at.desc())
        .limit(200)
    )
    if booking_id:
        query = query.where(Booking.id == booking_id)
    return [
        BookingOut(
            id=booking.id,
            slot_id=slot.id,
            status=booking.status,
            starts_at=slot.starts_at,
            ends_at=slot.ends_at,
            mode=slot.mode,
            price_millimes=booking.price_millimes,
            teacher_id=slot.teacher_id,
            teacher_name=teacher_name,
            student_id=booking.student_id,
            student_name=student_name,
            reviewed=review_id is not None,
            **links(db, user, booking, slot),
        )
        for booking, slot, teacher_name, student_name, review_id in db.execute(query)
    ]


def links(db: Session, user: User, booking: Booking, slot: TeacherSlot) -> dict[str, str | None]:
    """L'enseignant voit toujours ses liens ; l'élève et ses parents seulement ceux d'une séance
    en ligne confirmée (le lien d'enregistrement, une fois la séance finie)."""
    teacher = user.role == "teacher"
    link = meeting.signed(db, slot.meeting_url, name=user.full_name, moderator=teacher)
    recording = f"/api/v1/bookings/{booking.id}/recording" if slot.recording_file else None
    if teacher:
        return {"meeting_url": link, "recording_url": recording}
    if booking.status != "confirmed" or slot.cancelled_at or slot.mode != "online":
        return {"meeting_url": None, "recording_url": None}
    finished = slot.ends_at <= datetime.now(UTC)
    return {
        "meeting_url": link if not finished else None,
        "recording_url": recording if finished else None,
    }


def own_booking(db: Session, user: User, booking_id: uuid.UUID) -> tuple[Booking, TeacherSlot]:
    row = db.execute(
        select(Booking, TeacherSlot)
        .join(TeacherSlot, TeacherSlot.id == Booking.slot_id)
        .where(Booking.id == booking_id, visible_to(user))
        .with_for_update(of=Booking)
    ).first()
    if row is None:
        raise NOT_FOUND
    return row[0], row[1]


def cancel(db: Session, actor: User, booking: Booking, slot: TeacherSlot) -> None:
    if booking.status == "cancelled" or slot.starts_at <= datetime.now(UTC):
        raise ApiError(409, "not_cancellable", "This booking can no longer be changed")
    booking.status = "cancelled"
    others = family_of(db, booking.student_id) if actor.id == slot.teacher_id else [slot.teacher_id]
    notify(db, others, "booking_cancelled", at=iso(slot))
