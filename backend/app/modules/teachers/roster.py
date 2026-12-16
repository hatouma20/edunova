"""Les élèves d'un enseignant : inscrits à ses cours, élèves ayant réservé une séance, et élèves
dont il a accepté la demande de séance. Une seule définition, pour la page et le tableau de bord.
"""

import uuid

from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.booking.models import Booking, SessionRequest, TeacherSlot
from app.modules.courses.models import Course, Enrollment
from app.modules.users.models import User


class StudentLine(BaseModel):
    id: uuid.UUID
    full_name: str
    level: str | None
    courses: int  # cours de l'enseignant suivis
    sessions: int  # séances réservées, annulées exclues
    accepted_request: bool  # l'enseignant a accepté sa demande de séance


def roster(db: Session, teacher_id: uuid.UUID) -> list[StudentLine]:
    courses = {
        student_id: total
        for student_id, total in db.execute(
            select(Enrollment.student_id, func.count())
            .join(Course, Course.id == Enrollment.course_id)
            .where(Course.teacher_id == teacher_id)
            .group_by(Enrollment.student_id)
        )
    }
    sessions = {
        student_id: total
        for student_id, total in db.execute(
            select(Booking.student_id, func.count())
            .join(TeacherSlot, TeacherSlot.id == Booking.slot_id)
            .where(TeacherSlot.teacher_id == teacher_id, Booking.status != "cancelled")
            .group_by(Booking.student_id)
        )
    }
    accepted = set(
        db.scalars(
            select(SessionRequest.student_id).where(
                SessionRequest.teacher_id == teacher_id, SessionRequest.status == "accepted"
            )
        )
    )
    ids = set(courses) | set(sessions) | accepted
    if not ids:
        return []
    users = db.scalars(select(User).where(User.id.in_(ids), User.is_active)).all()
    lines = [
        StudentLine(
            id=user.id,
            full_name=user.full_name,
            level=user.level,
            courses=courses.get(user.id, 0),
            sessions=sessions.get(user.id, 0),
            accepted_request=user.id in accepted,
        )
        for user in users
    ]
    return sorted(lines, key=lambda line: line.full_name.casefold())
