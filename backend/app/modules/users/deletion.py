"""Suppression définitive d'un compte. La base efface en cascade ce qui désigne la personne ;
ici sont traitées les traces que la cascade ne voit pas, et les personnes à prévenir."""

import uuid
from collections.abc import Sequence
from datetime import UTC, datetime

from sqlalchemy import ColumnElement, Row, delete, select, update
from sqlalchemy.orm import Session

from app.modules.booking.models import ACTIVE_STATUSES, Booking, TeacherSlot
from app.modules.booking.service import family_of, iso
from app.modules.courses.models import Course, Enrollment
from app.modules.notifications.models import Notification
from app.modules.notifications.service import notify
from app.modules.users import service
from app.modules.users.models import AuditLog, ParentLink, User


def upcoming() -> list[ColumnElement[bool]]:
    return [Booking.status.in_(ACTIVE_STATUSES), TeacherSlot.starts_at > datetime.now(UTC)]


def bookings_of(db: Session, *where: ColumnElement[bool]) -> Sequence[Row[uuid.UUID, TeacherSlot]]:
    query = select(Booking.student_id, TeacherSlot).join(TeacherSlot).where(*where)
    return db.execute(query).all()


def farewell_to_students(db: Session, teacher: User) -> None:
    """Les familles apprennent ce qui disparaît avec le compte de l'enseignant."""
    for student_id, slot in bookings_of(db, TeacherSlot.teacher_id == teacher.id, *upcoming()):
        notify(db, family_of(db, student_id), "booking_cancelled", at=iso(slot))
    enrolled = (
        select(Enrollment.student_id, Course.title)
        .join(Course)
        .where(Course.teacher_id == teacher.id)
    )
    for student_id, title in db.execute(enrolled):
        notify(db, family_of(db, student_id), "course_removed", title=title)


def leave_teachers(db: Session, student: User) -> None:
    """Annonce les séances libérées et retire le nom de l'élève des demandes déjà reçues."""
    for _, slot in bookings_of(db, Booking.student_id == student.id):
        db.execute(
            delete(Notification).where(
                Notification.user_id == slot.teacher_id,
                Notification.params["student"].astext == student.full_name,
                Notification.params["at"].astext == iso(slot),
            )
        )
    for _, slot in bookings_of(db, Booking.student_id == student.id, *upcoming()):
        notify(db, [slot.teacher_id], "booking_cancelled", at=iso(slot))


def erase(db: Session, user: User) -> None:
    if user.role == "teacher":
        farewell_to_students(db, user)
    else:
        leave_teachers(db, user)
    # Le journal garde l'action, plus l'adresse IP de la personne.
    db.execute(update(AuditLog).where(AuditLog.actor_id == user.id).values(ip=None))
    db.delete(user)
    db.flush()


def minor_children(db: Session, parent: User, adult_age: int) -> list[User]:
    """Un enfant devenu majeur, ou suivi par un autre parent, garde son compte."""
    children = db.scalars(
        select(User)
        .join(ParentLink, ParentLink.child_id == User.id)
        .where(ParentLink.parent_id == parent.id)
    ).all()
    other_parent = select(ParentLink.child_id).where(ParentLink.parent_id != parent.id)
    shared = set(db.scalars(other_parent))
    return [
        child
        for child in children
        if child.id not in shared and service.to_out(child, adult_age).is_minor
    ]


def delete_account(db: Session, user: User, actor: User | None, adult_age: int) -> None:
    """Efface la personne, avec ses enfants mineurs si c'est un parent. Sans valider."""
    family = minor_children(db, user, adult_age) if user.role == "parent" else []
    actor_id = actor.id if actor else None
    for person in [*family, user]:
        service.audit(db, "user.account_deleted", actor_id, str(person.id))
        erase(db, person)


def impact(db: Session, teacher: User) -> dict[str, int]:
    """Ce qui disparaîtra avec le compte, à montrer avant de confirmer."""
    courses = db.scalars(select(Course.id).where(Course.teacher_id == teacher.id)).all()
    students = db.scalars(
        select(Enrollment.student_id).where(Enrollment.course_id.in_(courses)).distinct()
    ).all()
    sessions = bookings_of(db, TeacherSlot.teacher_id == teacher.id, *upcoming())
    return {"courses": len(courses), "students": len(students), "bookings": len(sessions)}
