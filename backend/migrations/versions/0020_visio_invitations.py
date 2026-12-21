"""visio : réponses aux invitations, enregistrement automatique des séances individuelles

Revision ID: 0020
Revises: 0019
"""

import sqlalchemy as sa
from alembic import op

revision = "0020"
down_revision = "0019"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "session_responses",
        sa.Column(
            "session_id",
            sa.Uuid(),
            sa.ForeignKey("class_sessions.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
        ),
        sa.Column("answer", sa.String(3), nullable=False),
        sa.Column(
            "answered_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.CheckConstraint("answer IN ('yes','no')", name="answer"),
    )
    # La vidéo d'une séance individuelle arrive de l'enregistreur, plus de lien collé à la main.
    op.add_column("teacher_slots", sa.Column("recording_file", sa.String(200)))
    op.add_column("teacher_slots", sa.Column("recording_size", sa.Integer()))
    op.drop_column("teacher_slots", "recording_url")


def downgrade() -> None:
    op.add_column("teacher_slots", sa.Column("recording_url", sa.String(300)))
    op.drop_column("teacher_slots", "recording_size")
    op.drop_column("teacher_slots", "recording_file")
    op.drop_table("session_responses")
