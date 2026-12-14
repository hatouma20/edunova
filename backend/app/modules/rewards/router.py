"""Points et badges, recalculés à chaque lecture depuis le travail enregistré.

Rien n'est stocké et aucun classement entre élèves n'existe : ce sont des mineurs.
"""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.assessments.models import Assessment, Submission
from app.modules.courses.models import Certificate, Course, Lesson, LessonResult
from app.modules.users.deps import Db, require_role
from app.modules.users.models import ParentLink, User

QUIZ_PASSED, QUIZ_PERFECT, CERTIFICATE, HOMEWORK = 10, 5, 50, 10

# code du badge → (ce qu'il compte, objectif)
BADGES = {
    "first_quiz": ("passed", 1),
    "ten_quizzes": ("passed", 10),
    "perfect": ("perfect", 5),
    "explorer": ("subjects", 3),
    "diligent": ("homework", 5),
    "graduate": ("certificates", 1),
}

router = APIRouter(tags=["rewards"])
Learner = Annotated[User, Depends(require_role("student", "parent"))]


class Badge(BaseModel):
    code: str
    value: int
    target: int


class Rewards(BaseModel):
    student_id: uuid.UUID
    student_name: str
    points: int
    badges: list[Badge]


def rewards_of(db: Session, student: User) -> Rewards:
    # « Réussi » : au moins la moitié des réponses, comme pour l'attestation.
    quizzes = db.execute(
        select(LessonResult.score, LessonResult.total, Course.subject)
        .join(Lesson, Lesson.id == LessonResult.lesson_id)
        .join(Course, Course.id == Lesson.course_id)
        .where(
            LessonResult.student_id == student.id,
            LessonResult.total > 0,
            2 * LessonResult.score >= LessonResult.total,
        )
    ).all()
    copies = db.scalars(
        select(Submission.answers)
        .join(Assessment, Assessment.id == Submission.assessment_id)
        .where(
            Submission.student_id == student.id,
            Submission.submitted_at.is_not(None),
            Assessment.kind == "homework",
        )
    )
    counts = {
        "passed": len(quizzes),
        "perfect": sum(score == total for score, total, _ in quizzes),
        "subjects": len({subject for _, _, subject in quizzes}),
        # Une copie rendue vide ne compte pas.
        "homework": sum(any(answer not in (None, "") for answer in answers) for answers in copies),
        "certificates": db.scalar(select(func.count()).where(Certificate.student_id == student.id))
        or 0,
    }
    return Rewards(
        student_id=student.id,
        student_name=student.full_name,
        points=QUIZ_PASSED * counts["passed"]
        + QUIZ_PERFECT * counts["perfect"]
        + CERTIFICATE * counts["certificates"]
        + HOMEWORK * counts["homework"],
        badges=[
            Badge(code=code, value=min(counts[counted], target), target=target)
            for code, (counted, target) in BADGES.items()
        ],
    )


@router.get("/my/rewards")
def my_rewards(user: Learner, db: Db) -> list[Rewards]:
    if user.role == "student":
        return [rewards_of(db, user)]
    children = db.scalars(
        select(User)
        .join(ParentLink, ParentLink.child_id == User.id)
        .where(ParentLink.parent_id == user.id)
        .order_by(User.full_name)
    )
    return [rewards_of(db, child) for child in children]
