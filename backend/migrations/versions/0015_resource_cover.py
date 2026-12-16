"""couverture des livres et documents : première page du PDF, créée à la première demande

Revision ID: 0015
Revises: 0014
"""

import sqlalchemy as sa
from alembic import op

revision = "0015"
down_revision = "0014"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("resources", sa.Column("cover", sa.LargeBinary()))
    # Faux tant qu'on n'a pas essayé : un PDF illisible n'est pas retenté à chaque affichage.
    op.add_column(
        "resources",
        sa.Column("cover_done", sa.Boolean(), nullable=False, server_default=sa.false()),
    )


def downgrade() -> None:
    op.drop_column("resources", "cover_done")
    op.drop_column("resources", "cover")
