"""séries d'exercices et examens indépendants d'un cours (matière, niveau, section)

Revision ID: 0021
Revises: 0020
"""

import sqlalchemy as sa
from alembic import op

revision = "0021"
down_revision = "0020"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("assessments", sa.Column("teacher_id", sa.Uuid(), nullable=True))
    op.add_column("assessments", sa.Column("subject", sa.String(32)))
    op.add_column("assessments", sa.Column("level", sa.String(8)))
    op.add_column("assessments", sa.Column("track", sa.String(16)))
    # Les travaux existants appartiennent à l'enseignant de leur cours.
    op.execute(
        "UPDATE assessments SET teacher_id = courses.teacher_id "
        "FROM courses WHERE courses.id = assessments.course_id"
    )
    op.alter_column("assessments", "teacher_id", nullable=False)
    op.create_foreign_key(
        "fk_assessments_teacher_id_users",
        "assessments",
        "users",
        ["teacher_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_index("ix_assessments_teacher_id", "assessments", ["teacher_id"])
    op.alter_column("assessments", "course_id", nullable=True)
    op.create_check_constraint(
        op.f("ck_assessments_audience"),
        "assessments",
        "course_id IS NOT NULL OR (level IS NOT NULL AND subject IS NOT NULL)",
    )


def downgrade() -> None:
    op.execute("DELETE FROM assessments WHERE course_id IS NULL")
    op.drop_constraint(op.f("ck_assessments_audience"), "assessments", type_="check")
    op.alter_column("assessments", "course_id", nullable=False)
    op.drop_index("ix_assessments_teacher_id", table_name="assessments")
    op.drop_constraint("fk_assessments_teacher_id_users", "assessments", type_="foreignkey")
    op.drop_column("assessments", "track")
    op.drop_column("assessments", "level")
    op.drop_column("assessments", "subject")
    op.drop_column("assessments", "teacher_id")
