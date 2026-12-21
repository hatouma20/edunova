import uuid

from fastapi import APIRouter
from sqlalchemy import ColumnElement, and_, or_, select
from sqlalchemy.dialects.postgresql import insert

from app.core.errors import ApiError
from app.modules.assessments import service
from app.modules.assessments.models import Assessment, Submission
from app.modules.assessments.schemas import (
    AnswersIn,
    CorrectionItem,
    PublicItem,
    SheetOut,
    Summary,
)
from app.modules.courses.models import Course, Enrollment
from app.modules.users.deps import CurrentUser, Db
from app.modules.users.models import ParentLink, User

router = APIRouter(tags=["assessments"])
NOT_FOUND = ApiError(404, "not_found", "Not found")


def reachable(db: Db, user: User, assessment_id: uuid.UUID) -> Assessment:
    """Élève inscrit à un cours encore disponible. Les parents ne composent pas."""
    if user.role != "student":
        raise ApiError(403, "forbidden", "Only students take assessments")
    assessment = db.get(Assessment, assessment_id)
    if assessment is None or assessment.status != "published":
        raise NOT_FOUND
    teacher = db.get(User, assessment.teacher_id)
    if teacher is None or not teacher.is_active:
        raise NOT_FOUND
    addressed = service.audience_ids(assessment).where(Enrollment.student_id == user.id)
    if db.scalar(addressed.limit(1)) is None:
        raise NOT_FOUND
    return assessment


def sheet(assessment: Assessment, copy: Submission | None) -> SheetOut:
    status = service.status_of(assessment, copy)
    # Un examen ne se lit qu'une fois commencé (ou après la date limite).
    hidden = assessment.kind == "exam" and copy is None and service.now() <= assessment.due_at
    # Le corrigé attend la date limite : un camarade peut encore composer.
    revealed = copy is not None and status != "in_progress" and service.now() > assessment.due_at
    corrections = None
    if revealed and copy is not None and copy.awarded is not None:
        corrections = [
            CorrectionItem(answer=q["answer"], explanation=q["explanation"], awarded=points)
            for q, points in zip(assessment.questions, copy.awarded, strict=True)
        ]
    running = copy is not None and status == "in_progress"
    return SheetOut(
        id=assessment.id,
        course_id=assessment.course_id,
        kind=assessment.kind,
        title=assessment.title,
        instructions=assessment.instructions,
        due_at=assessment.due_at,
        duration_minutes=assessment.duration_minutes,
        status=status,
        seconds_left=service.seconds_left(assessment, copy) if running and copy else None,
        questions=None
        if hidden
        else [
            PublicItem(type=q["type"], prompt=q["prompt"], choices=q["choices"], points=q["points"])
            for q in assessment.questions
        ],
        answers=copy.answers if copy else None,
        mark=service.mark_of(assessment, copy),
        feedback=copy.feedback if copy and status == "graded" else "",
        corrections=corrections,
    )


def current_copy(db: Db, assessment: Assessment, user: User) -> Submission | None:
    copy = service.locked_copy(db, assessment.id, user.id)
    service.close_if_expired(db, assessment, copy)
    return copy


def open_copy(db: Db, assessment: Assessment, user: User) -> Submission:
    """La copie en cours, créée au besoin pour un devoir ; un examen doit être démarré."""
    copy = current_copy(db, assessment, user)
    if copy and copy.submitted_at:
        db.commit()  # conserve la clôture automatique éventuelle
        raise ApiError(409, "already_submitted", "This copy was already handed in")
    if copy is None:
        if service.now() > assessment.due_at:
            raise ApiError(409, "assessment_closed", "The due date has passed")
        if assessment.kind == "exam":
            raise ApiError(409, "not_started", "Start the exam first")
        copy = create_copy(db, assessment, user)
    return copy


def create_copy(db: Db, assessment: Assessment, user: User) -> Submission:
    empty: list[int | str | None] = [None] * len(assessment.questions)
    db.execute(
        insert(Submission)
        .values(
            assessment_id=assessment.id,
            student_id=user.id,
            started_at=service.now(),
            answers=empty,
            feedback="",
        )
        .on_conflict_do_nothing()
    )
    copy = service.locked_copy(db, assessment.id, user.id)
    assert copy is not None  # noqa: S101
    return copy


@router.get("/my/assessments")
def mine(user: CurrentUser, db: Db) -> list[Summary]:
    who: ColumnElement[bool]
    if user.role == "parent":
        children = select(ParentLink.child_id).where(ParentLink.parent_id == user.id)
        who = Enrollment.student_id.in_(children)
    else:
        who = Enrollment.student_id == user.id
    attached = db.execute(
        select(Assessment, Course, User.id, User.full_name)
        .join(Course, Course.id == Assessment.course_id)
        .join(Enrollment, Enrollment.course_id == Course.id)
        .join(User, User.id == Enrollment.student_id)
        .where(Assessment.status == "published", who, *published_courses())
        .order_by(Assessment.due_at.desc(), User.full_name)
        .limit(200)
    ).all()
    # Séries indépendantes : une ligne par élève, même inscrit à plusieurs cours correspondants.
    standalone = db.execute(
        select(Assessment.id, User.id, User.full_name)
        .join(
            Course,
            and_(
                Course.teacher_id == Assessment.teacher_id,
                Course.level == Assessment.level,
                Course.subject == Assessment.subject,
                or_(Assessment.track.is_(None), Course.track == Assessment.track),
            ),
        )
        .join(Enrollment, Enrollment.course_id == Course.id)
        .join(User, User.id == Enrollment.student_id)
        .where(
            Assessment.course_id.is_(None),
            Assessment.status == "published",
            who,
            *published_courses(),
        )
        .distinct()
    ).all()
    lines: list[tuple[Assessment, Course | None, uuid.UUID, str]] = [
        (a, c, sid, name) for a, c, sid, name in attached
    ]
    for assessment_id, sid, name in standalone:
        found = db.get(Assessment, assessment_id)
        if found is not None:
            lines.append((found, None, sid, name))
    lines.sort(key=lambda line: (-line[0].due_at.timestamp(), line[3]))
    result = []
    for assessment, course, student_id, student_name in lines[:200]:
        copy = service.locked_copy(db, assessment.id, student_id)
        service.close_if_expired(db, assessment, copy)
        result.append(
            Summary(
                id=assessment.id,
                kind=assessment.kind,
                title=assessment.title,
                course_title=course.title if course else "",
                subject=course.subject if course else str(assessment.subject),
                level=course.level if course else str(assessment.level),
                track=course.track if course else assessment.track,
                due_at=assessment.due_at,
                duration_minutes=assessment.duration_minutes,
                student_id=student_id,
                student_name=student_name,
                status=service.status_of(assessment, copy),
                mark=service.mark_of(assessment, copy),
            )
        )
    db.commit()
    return result


def published_courses() -> list[ColumnElement[bool]]:
    teachers = select(User.id).where(User.is_active.is_(True))
    return [Course.status == "published", Course.teacher_id.in_(teachers)]


@router.get("/assessments/{assessment_id}")
def read(assessment_id: uuid.UUID, user: CurrentUser, db: Db) -> SheetOut:
    assessment = reachable(db, user, assessment_id)
    copy = current_copy(db, assessment, user)
    db.commit()
    return sheet(assessment, copy)


@router.post("/assessments/{assessment_id}/start")
def start(assessment_id: uuid.UUID, user: CurrentUser, db: Db) -> SheetOut:
    """Déclenche le chronomètre. Rappeler cette route ne le remet pas à zéro."""
    assessment = reachable(db, user, assessment_id)
    copy = current_copy(db, assessment, user)
    if copy is None:
        if service.now() > assessment.due_at:
            raise ApiError(409, "assessment_closed", "The due date has passed")
        copy = create_copy(db, assessment, user)
    db.commit()
    return sheet(assessment, copy)


@router.put("/assessments/{assessment_id}/answers", status_code=204)
def save(assessment_id: uuid.UUID, body: AnswersIn, user: CurrentUser, db: Db) -> None:
    assessment = reachable(db, user, assessment_id)
    service.check_answers(assessment, body.answers)
    open_copy(db, assessment, user).answers = body.answers
    db.commit()


@router.post("/assessments/{assessment_id}/submit")
def submit(assessment_id: uuid.UUID, body: AnswersIn, user: CurrentUser, db: Db) -> SheetOut:
    assessment = reachable(db, user, assessment_id)
    service.check_answers(assessment, body.answers)
    copy = open_copy(db, assessment, user)
    copy.answers = body.answers
    service.close(db, assessment, copy, service.now())
    db.commit()
    return sheet(assessment, copy)
