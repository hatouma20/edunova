"""liens de séance en ligne : visio et enregistrement collés par l'enseignant

Revision ID: 0018
Revises: 0017
"""

import sqlalchemy as sa
from alembic import op

revision = "0018"
down_revision = "0017"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("teacher_slots", sa.Column("meeting_url", sa.String(300)))
    op.add_column("teacher_slots", sa.Column("recording_url", sa.String(300)))


def downgrade() -> None:
    op.drop_column("teacher_slots", "recording_url")
    op.drop_column("teacher_slots", "meeting_url")
