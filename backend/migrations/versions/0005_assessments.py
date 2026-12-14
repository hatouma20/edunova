"""Devoirs, examens et copies.

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-14
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def fk(name: str, target: str, **kwargs: object) -> sa.Column:
    return sa.Column(name, sa.Uuid(), sa.ForeignKey(target, ondelete="CASCADE"), **kwargs)


def when(name: str, *, nullable: bool = False) -> sa.Column:
    return sa.Column(name, sa.DateTime(timezone=True), nullable=nullable)


def upgrade() -> None:
    op.create_table(
        "assessments",
        sa.Column("id", sa.Uuid(), primary_key=True),
        fk("course_id", "courses.id", nullable=False),
        sa.Column("kind", sa.String(10), nullable=False),
        sa.Column("title", sa.String(160), nullable=False),
        sa.Column("instructions", sa.Text(), nullable=False),
        when("due_at"),
        sa.Column("duration_minutes", sa.Integer()),
        sa.Column("status", sa.String(10), nullable=False),
        sa.Column("questions", postgresql.JSONB(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.CheckConstraint("kind IN ('homework','exam')", name="kind"),
        sa.CheckConstraint("status IN ('draft','published')", name="status"),
        sa.CheckConstraint("kind <> 'exam' OR duration_minutes IS NOT NULL", name="duration"),
    )
    op.create_index("ix_assessments_course_id", "assessments", ["course_id"])
    op.create_table(
        "submissions",
        fk("assessment_id", "assessments.id", primary_key=True),
        fk("student_id", "users.id", primary_key=True),
        when("started_at"),
        when("submitted_at", nullable=True),
        sa.Column("answers", postgresql.JSONB(), nullable=False),
        sa.Column("awarded", postgresql.JSONB()),
        sa.Column("feedback", sa.Text(), nullable=False),
    )
    op.create_index("ix_submissions_student_id", "submissions", ["student_id"])


def downgrade() -> None:
    op.drop_table("submissions")
    op.drop_table("assessments")
