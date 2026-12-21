"""« Mes données » : tout ce qui est rattaché à une personne, sans aucun secret."""

from typing import Any

from fastapi import Response
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from sqlalchemy import ColumnElement, Table, or_, select

from app.core.db import Base
from app.modules.assessments.models import Assessment
from app.modules.booking.models import Booking, Review, TeacherSlot
from app.modules.courses.models import Attachment, Course, Enrollment, Lesson, Question
from app.modules.users.deps import Db
from app.modules.users.models import User

# Secrets, et contenu binaire des PDF (la personne l'a déjà ou le télécharge depuis la leçon).
HIDDEN = {"password_hash", "token_hash", "csrf_token", "data"}


def rows(db: Db, table: Table, *where: ColumnElement[bool]) -> list[dict[str, Any]]:
    columns = [column for column in table.columns if column.name not in HIDDEN]
    return [dict(row) for row in db.execute(select(*columns).where(*where)).mappings()]


def table_of(model: type[Base]) -> Table:
    return Base.metadata.tables[model.__tablename__]


def collect(db: Db, user: User) -> dict[str, Any]:
    users = table_of(User)
    data: dict[str, Any] = {"account": rows(db, users, users.c.id == user.id)[0]}

    # Toute table qui désigne un utilisateur, y compris celles ajoutées plus tard.
    for table in Base.metadata.sorted_tables:
        links = [key.parent for key in table.foreign_keys if key.column.table.name == "users"]
        if links and table.name != "auth_sessions":
            data[table.name] = rows(db, table, or_(*[column == user.id for column in links]))

    # Ce qui n'est rattaché qu'indirectement.
    followed = (
        select(Course.id, Course.title).join(Enrollment).where(Enrollment.student_id == user.id)
    )
    data["followed_courses"] = [dict(row) for row in db.execute(followed).mappings()]
    booked = select(Booking.id).where(Booking.student_id == user.id)
    data["reviews"] = rows(db, table_of(Review), Review.booking_id.in_(booked))
    slots = select(Booking.slot_id).where(Booking.student_id == user.id)
    data["booked_slots"] = rows(db, table_of(TeacherSlot), TeacherSlot.id.in_(slots))
    own = select(Course.id).where(Course.teacher_id == user.id)
    data["lessons"] = rows(db, table_of(Lesson), Lesson.course_id.in_(own))
    own_lessons = select(Lesson.id).where(Lesson.course_id.in_(own))
    data["questions"] = rows(db, table_of(Question), Question.lesson_id.in_(own_lessons))
    data["attachments"] = rows(db, table_of(Attachment), Attachment.lesson_id.in_(own_lessons))
    data["assessments"] = rows(db, table_of(Assessment), Assessment.teacher_id == user.id)
    return data


def download(db: Db, user: User) -> Response:
    return JSONResponse(
        jsonable_encoder(collect(db, user)),
        headers={
            "Content-Disposition": 'attachment; filename="edunova-mes-donnees.json"',
            "Cache-Control": "no-store",
        },
    )
