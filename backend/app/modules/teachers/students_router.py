from fastapi import APIRouter

from app.modules.booking.router import Teacher
from app.modules.teachers import roster
from app.modules.users.deps import Db

router = APIRouter(tags=["teachers"])


@router.get("/teacher/students")
def my_students(teacher: Teacher, db: Db) -> list[roster.StudentLine]:
    return roster.roster(db, teacher.id)
