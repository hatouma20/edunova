import uuid

from fastapi import APIRouter
from sqlalchemy import select

from app.core.errors import ApiError
from app.modules.assessments import service
from app.modules.assessments.models import Assessment, Submission
from app.modules.assessments.schemas import (
    AssessmentIn,
    AssessmentOut,
    CopyDetail,
    CopyOut,
    GradeIn,
    ItemIn,
    PublishIn,
    StandaloneIn,
    TeacherListItem,
)
from app.modules.courses.models import Course
from app.modules.courses.teacher_router import NOT_FOUND, Teacher, own_course
from app.modules.users.deps import Db
from app.modules.users.models import User

router = APIRouter(prefix="/teacher", tags=["assessments"])


def own_assessment(db: Db, teacher: User, assessment_id: uuid.UUID) -> Assessment:
    assessment = db.get(Assessment, assessment_id)
    if assessment is None:
        raise NOT_FOUND
    if assessment.teacher_id != teacher.id:
        raise NOT_FOUND
    return assessment


def to_out(assessment: Assessment) -> AssessmentOut:
    data = {name: getattr(assessment, name) for name in AssessmentOut.model_fields}
    return AssessmentOut.model_validate(data)


def has_copies(db: Db, assessment_id: uuid.UUID) -> bool:
    query = select(Submission.student_id).where(Submission.assessment_id == assessment_id)
    return db.scalar(query.limit(1)) is not None


def values(body: AssessmentIn) -> dict[str, object]:
    data = body.model_dump()
    data["questions"] = [question.model_dump() for question in body.questions]
    return data


@router.get("/assessments")
def all_assessments(teacher: Teacher, db: Db) -> list[TeacherListItem]:
    """Tous les devoirs et examens de l'enseignant, avec ou sans cours."""
    rows = db.execute(
        select(Assessment, Course)
        .outerjoin(Course, Course.id == Assessment.course_id)
        .where(Assessment.teacher_id == teacher.id)
        .order_by(Assessment.due_at.desc(), Assessment.title)
    ).all()
    copies: dict[uuid.UUID, list[Submission]] = {}
    ids = [item.id for item, _ in rows]
    for copy in db.scalars(select(Submission).where(Submission.assessment_id.in_(ids))):
        copies.setdefault(copy.assessment_id, []).append(copy)
    return [
        TeacherListItem(
            id=item.id,
            course_id=item.course_id,
            course_title=course.title if course else "",
            subject=course.subject if course else str(item.subject),
            level=course.level if course else str(item.level),
            track=course.track if course else item.track,
            kind=item.kind,
            title=item.title,
            status=item.status,
            due_at=item.due_at,
            duration_minutes=item.duration_minutes,
            questions=len(item.questions),
            points=sum(int(q["points"]) for q in item.questions),
            copies=len(copies.get(item.id, [])),
            to_grade=sum(
                1
                for copy in copies.get(item.id, [])
                if copy.submitted_at is not None and (copy.awarded is None or None in copy.awarded)
            ),
        )
        for item, course in rows
    ]


@router.get("/courses/{course_id}/assessments")
def course_assessments(course_id: uuid.UUID, teacher: Teacher, db: Db) -> list[AssessmentOut]:
    own_course(db, teacher, course_id)
    query = select(Assessment).where(Assessment.course_id == course_id)
    return [to_out(item) for item in db.scalars(query.order_by(Assessment.due_at))]


@router.post("/courses/{course_id}/assessments", status_code=201)
def create(course_id: uuid.UUID, body: AssessmentIn, teacher: Teacher, db: Db) -> AssessmentOut:
    own_course(db, teacher, course_id)
    assessment = Assessment(course_id=course_id, teacher_id=teacher.id, **values(body))
    db.add(assessment)
    db.commit()
    return to_out(assessment)


@router.post("/assessments", status_code=201)
def create_standalone(body: StandaloneIn, teacher: Teacher, db: Db) -> AssessmentOut:
    """Une série d'exercices ou un examen sans cours : visé par matière, niveau et section."""
    assessment = Assessment(teacher_id=teacher.id, **values(body))
    db.add(assessment)
    db.commit()
    return to_out(assessment)


@router.get("/assessments/{assessment_id}")
def read(assessment_id: uuid.UUID, teacher: Teacher, db: Db) -> AssessmentOut:
    return to_out(own_assessment(db, teacher, assessment_id))


@router.put("/assessments/{assessment_id}")
def update(assessment_id: uuid.UUID, body: AssessmentIn, teacher: Teacher, db: Db) -> AssessmentOut:
    assessment = own_assessment(db, teacher, assessment_id)
    if has_copies(db, assessment_id):
        # Les copies renvoient aux questions par leur rang : la structure ne peut plus changer.
        same = body.kind == assessment.kind and [q.type for q in body.questions] == [
            q["type"] for q in assessment.questions
        ]
        if not same:
            raise ApiError(
                409,
                "assessment_structure_locked",
                "Students already started: keep the same questions",
            )
    for field, value in values(body).items():
        setattr(assessment, field, value)
    db.commit()
    return to_out(assessment)


@router.delete("/assessments/{assessment_id}", status_code=204)
def delete(assessment_id: uuid.UUID, teacher: Teacher, db: Db, confirm: bool = False) -> None:
    assessment = own_assessment(db, teacher, assessment_id)
    if (assessment.status == "published" or has_copies(db, assessment_id)) and not confirm:
        raise ApiError(
            409, "confirmation_required", "Confirm the deletion: published work and copies are lost"
        )
    db.delete(assessment)
    db.commit()


@router.post("/assessments/{assessment_id}/publish")
def publish(assessment_id: uuid.UUID, body: PublishIn, teacher: Teacher, db: Db) -> AssessmentOut:
    assessment = own_assessment(db, teacher, assessment_id)
    if not body.published:
        if has_copies(db, assessment_id):
            raise ApiError(409, "assessment_started", "Students have already started")
        assessment.status = "draft"
    elif assessment.status != "published":
        if (
            assessment.course_id is not None
            and own_course(db, teacher, assessment.course_id).status != "published"
        ):
            raise ApiError(409, "course_not_published", "Publish the course first")
        if assessment.due_at <= service.now():
            raise ApiError(422, "due_in_the_past", "The due date must be in the future")
        assessment.status = "published"
        service.announce_publication(db, assessment)
    db.commit()
    return to_out(assessment)


@router.get("/assessments/{assessment_id}/submissions")
def submissions(assessment_id: uuid.UUID, teacher: Teacher, db: Db) -> list[CopyOut]:
    assessment = own_assessment(db, teacher, assessment_id)
    rows = db.execute(
        select(Submission, User.full_name)
        .join(User, User.id == Submission.student_id)
        .where(Submission.assessment_id == assessment_id)
        .order_by(User.full_name)
        .with_for_update(of=Submission)
    ).all()
    copies = []
    for copy, name in rows:
        service.close_if_expired(db, assessment, copy)
        copies.append(
            CopyOut(
                student_id=copy.student_id,
                student_name=name,
                status=service.status_of(assessment, copy),
                mark=service.mark_of(assessment, copy),
            )
        )
    db.commit()
    return copies


def detail(db: Db, assessment: Assessment, copy: Submission) -> CopyDetail:
    student = db.get(User, copy.student_id)
    return CopyDetail(
        course_id=assessment.course_id,
        student_id=copy.student_id,
        student_name=student.full_name if student else "",
        status=service.status_of(assessment, copy),
        mark=service.mark_of(assessment, copy),
        answers=copy.answers,
        awarded=copy.awarded,
        feedback=copy.feedback,
        questions=[ItemIn.model_validate(question) for question in assessment.questions],
    )


@router.get("/assessments/{assessment_id}/submissions/{student_id}")
def read_copy(
    assessment_id: uuid.UUID, student_id: uuid.UUID, teacher: Teacher, db: Db
) -> CopyDetail:
    assessment = own_assessment(db, teacher, assessment_id)
    copy = service.locked_copy(db, assessment_id, student_id)
    if copy is None:
        raise NOT_FOUND
    service.close_if_expired(db, assessment, copy)
    db.commit()
    return detail(db, assessment, copy)


@router.post("/assessments/{assessment_id}/submissions/{student_id}/grade")
def grade(
    assessment_id: uuid.UUID, student_id: uuid.UUID, body: GradeIn, teacher: Teacher, db: Db
) -> CopyDetail:
    assessment = own_assessment(db, teacher, assessment_id)
    copy = service.locked_copy(db, assessment_id, student_id)
    if copy is None:
        raise NOT_FOUND
    service.close_if_expired(db, assessment, copy)
    if copy.awarded is None:
        raise ApiError(409, "not_submitted", "This copy has not been handed in")
    awarded = list(copy.awarded)
    for index, points in body.points.items():
        if not 0 <= index < len(awarded) or points > assessment.questions[index]["points"]:
            raise ApiError(422, "validation_error", "Points out of range")
        awarded[index] = points
    was_graded = service.mark_of(assessment, copy) is not None
    copy.awarded, copy.feedback = awarded, body.feedback
    if not was_graded and service.mark_of(assessment, copy) is not None:
        service.announce_grade(db, assessment, student_id)
    db.commit()
    return detail(db, assessment, copy)
