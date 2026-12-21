"""images importées pour les séries sans cours : rattachées à l'enseignant

Revision ID: 0022
Revises: 0021
"""

import sqlalchemy as sa
from alembic import op

revision = "0022"
down_revision = "0021"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("lesson_images", sa.Column("teacher_id", sa.Uuid(), nullable=True))
    op.create_foreign_key(
        "fk_lesson_images_teacher_id_users",
        "lesson_images",
        "users",
        ["teacher_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_index("ix_lesson_images_teacher_id", "lesson_images", ["teacher_id"])
    op.alter_column("lesson_images", "course_id", nullable=True)
    op.create_check_constraint(
        op.f("ck_lesson_images_owner"),
        "lesson_images",
        "course_id IS NOT NULL OR teacher_id IS NOT NULL",
    )


def downgrade() -> None:
    op.drop_constraint(op.f("ck_lesson_images_owner"), "lesson_images", type_="check")
    # Les images d'une série sans cours n'ont pas de cours où se ranger.
    op.execute("DELETE FROM lesson_images WHERE course_id IS NULL")
    op.alter_column("lesson_images", "course_id", nullable=False)
    op.drop_index("ix_lesson_images_teacher_id", table_name="lesson_images")
    op.drop_constraint("fk_lesson_images_teacher_id_users", "lesson_images", type_="foreignkey")
    op.drop_column("lesson_images", "teacher_id")
