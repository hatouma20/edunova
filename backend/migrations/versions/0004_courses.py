"""Cours, leçons, quiz, inscriptions et résultats.

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-14
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def fk(name: str, target: str, **kwargs: object) -> sa.Column:
    return sa.Column(name, sa.Uuid(), sa.ForeignKey(target, ondelete="CASCADE"), **kwargs)


def timestamp(name: str) -> sa.Column:
    return sa.Column(name, sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False)


def text(name: str) -> sa.Column:
    return sa.Column(name, sa.Text(), nullable=False)


def integer(name: str) -> sa.Column:
    return sa.Column(name, sa.Integer(), nullable=False)


def upgrade() -> None:
    op.create_table(
        "courses",
        sa.Column("id", sa.Uuid(), primary_key=True),
        fk("teacher_id", "users.id", nullable=False),
        sa.Column("title", sa.String(160), nullable=False),
        text("description"),
        sa.Column("subject", sa.String(32), nullable=False),
        sa.Column("level", sa.String(8), nullable=False),
        sa.Column("language", sa.String(2), nullable=False),
        sa.Column("status", sa.String(10), nullable=False),
        timestamp("created_at"),
        sa.CheckConstraint("status IN ('draft','published')", name="status"),
    )
    op.create_index("ix_courses_teacher_id", "courses", ["teacher_id"])
    op.create_table(
        "lessons",
        sa.Column("id", sa.Uuid(), primary_key=True),
        fk("course_id", "courses.id", nullable=False),
        integer("position"),
        sa.Column("title", sa.String(160), nullable=False),
        text("content"),
        sa.Column("video_url", sa.String(300)),
    )
    op.create_index("ix_lessons_course_id", "lessons", ["course_id"])
    op.create_table(
        "questions",
        sa.Column("id", sa.Integer(), primary_key=True),
        fk("lesson_id", "lessons.id", nullable=False),
        integer("position"),
        text("prompt"),
        sa.Column("choices", postgresql.ARRAY(sa.String(300)), nullable=False),
        integer("answer"),
        text("explanation"),
    )
    op.create_index("ix_questions_lesson_id", "questions", ["lesson_id"])
    op.create_table(
        "enrollments",
        fk("course_id", "courses.id", primary_key=True),
        fk("student_id", "users.id", primary_key=True),
        timestamp("created_at"),
    )
    op.create_index("ix_enrollments_student_id", "enrollments", ["student_id"])
    op.create_table(
        "lesson_results",
        fk("lesson_id", "lessons.id", primary_key=True),
        fk("student_id", "users.id", primary_key=True),
        integer("score"),
        integer("total"),
        timestamp("completed_at"),
    )
    op.create_index("ix_lesson_results_student_id", "lesson_results", ["student_id"])


def downgrade() -> None:
    for table in ("lesson_results", "enrollments", "questions", "lessons", "courses"):
        op.drop_table(table)
