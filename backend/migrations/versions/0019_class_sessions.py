"""séances de classe : visio d'un cours, lien envoyé aux élèves, enregistrement

Revision ID: 0019
Revises: 0018
"""

import sqlalchemy as sa
from alembic import op

revision = "0019"
down_revision = "0018"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "class_sessions",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "course_id", sa.Uuid(), sa.ForeignKey("courses.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("title", sa.String(120), nullable=False),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ends_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("room", sa.String(60), nullable=False, unique=True),
        sa.Column("meeting_url", sa.String(300), nullable=False),
        sa.Column("recording_file", sa.String(200)),
        sa.Column("recording_size", sa.Integer()),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.CheckConstraint("ends_at > starts_at", name="order"),
    )
    op.create_index("ix_class_sessions_course_id", "class_sessions", ["course_id"])
    op.create_index("ix_class_sessions_starts_at", "class_sessions", ["starts_at"])


def downgrade() -> None:
    op.drop_table("class_sessions")
