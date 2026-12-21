"""Règles de notation et de temps. L'heure du serveur fait foi."""

import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import Select, select
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.modules.assessments.models import Assessment, Submission
from app.modules.assessments.schemas import Status
from app.modules.booking.service import family_of
from app.modules.courses.models import Course, Enrollment
from app.modules.notifications.service import notify

GRACE = timedelta(seconds=30)  # latence réseau à l'envoi


def now() -> datetime:
    return datetime.now(UTC)


def deadline(assessment: Assessment, submission: Submission) -> datetime:
    if assessment.duration_minutes is None:
        return assessment.due_at
    end = submission.started_at + timedelta(minutes=assessment.duration_minutes)
    return min(end, assessment.due_at)


def seconds_left(assessment: Assessment, submission: Submission) -> int:
    return max(int((deadline(assessment, submission) - now()).total_seconds()), 0)


def auto_grade(assessment: Assessment, answers: list[int | str | None]) -> list[int | None]:
    """QCM : corrigés ici. Réponse vide : 0. Réponse rédigée : à l'enseignant."""
    awarded: list[int | None] = []
    for item, given in zip(assessment.questions, answers, strict=True):
        if item["type"] == "choice":
            awarded.append(item["points"] if given == item["answer"] else 0)
        elif isinstance(given, str) and given.strip():
            awarded.append(None)
        else:
            awarded.append(0)
    return awarded


def mark_of(assessment: Assessment, submission: Submission | None) -> float | None:
    if submission is None or submission.awarded is None or None in submission.awarded:
        return None
    total = sum(item["points"] for item in assessment.questions)
    got = sum(p or 0 for p in submission.awarded)
    return float(round(20 * got / total, 2))


def status_of(assessment: Assessment, submission: Submission | None) -> Status:
    if submission is None:
        return "missed" if now() > assessment.due_at else "todo"
    if submission.submitted_at is None:
        return "in_progress"
    return "graded" if mark_of(assessment, submission) is not None else "submitted"


def close(db: Session, assessment: Assessment, submission: Submission, at: datetime) -> None:
    submission.submitted_at = at
    submission.awarded = auto_grade(assessment, submission.answers)
    if mark_of(assessment, submission) is not None:
        announce_grade(db, assessment, submission.student_id)


def close_if_expired(db: Session, assessment: Assessment, submission: Submission | None) -> None:
    """Temps écoulé sans envoi : les réponses enregistrées valent copie."""
    if submission is None or submission.submitted_at is not None:
        return
    end = deadline(assessment, submission)
    if now() > end + GRACE:
        close(db, assessment, submission, end)


def announce_grade(db: Session, assessment: Assessment, student_id: uuid.UUID) -> None:
    notify(db, family_of(db, student_id), "assessment_graded", title=assessment.title)


def audience_ids(assessment: Assessment) -> Select[tuple[uuid.UUID]]:
    """Les élèves visés : inscrits à son cours, ou à un cours publié du même enseignant qui
    correspond à la matière, au niveau et à la section d'une série indépendante."""
    query = (
        select(Enrollment.student_id)
        .join(Course, Course.id == Enrollment.course_id)
        .where(Course.status == "published")
    )
    if assessment.course_id is not None:
        return query.where(Course.id == assessment.course_id)
    query = query.where(
        Course.teacher_id == assessment.teacher_id,
        Course.level == assessment.level,
        Course.subject == assessment.subject,
    )
    return query if assessment.track is None else query.where(Course.track == assessment.track)


def announce_publication(db: Session, assessment: Assessment) -> None:
    students = db.scalars(audience_ids(assessment).distinct())
    recipients = [user_id for student in students for user_id in family_of(db, student)]
    notify(
        db,
        recipients,
        f"{assessment.kind}_published",
        title=assessment.title,
        at=assessment.due_at.astimezone(UTC).isoformat(),
    )


def locked_copy(db: Session, assessment_id: uuid.UUID, student_id: uuid.UUID) -> Submission | None:
    query = select(Submission).where(
        Submission.assessment_id == assessment_id, Submission.student_id == student_id
    )
    return db.scalar(query.with_for_update())


def check_answers(assessment: Assessment, answers: list[int | str | None]) -> None:
    if len(answers) != len(assessment.questions):
        raise ApiError(422, "validation_error", "One answer per question is expected")
