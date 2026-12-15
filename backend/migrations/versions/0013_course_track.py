"""filière facultative sur un cours

Revision ID: 0013
Revises: 0012
"""

import sqlalchemy as sa
from alembic import op

revision = "0013"
down_revision = "0012"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # NULL : le cours vaut pour toutes les filières.
    op.add_column("courses", sa.Column("track", sa.String(16)))


def downgrade() -> None:
    op.drop_column("courses", "track")
