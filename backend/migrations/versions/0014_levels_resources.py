"""niveau de l'élève et bibliothèque publique (documents, livres, vidéos)

Revision ID: 0014
Revises: 0013
"""

import sqlalchemy as sa
from alembic import op

revision = "0014"
down_revision = "0013"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # NULL : l'élève n'a pas encore choisi sa classe.
    op.add_column("users", sa.Column("level", sa.String(16)))
    op.create_table(
        "resources",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("kind", sa.String(10), nullable=False),
        sa.Column("title", sa.String(160), nullable=False),
        sa.Column("description", sa.String(500)),
        sa.Column("subject", sa.String(32), nullable=False),
        sa.Column("level", sa.String(16), nullable=False),
        sa.Column("url", sa.String(500)),
        sa.Column("filename", sa.String(160)),
        sa.Column("size", sa.Integer()),
        sa.Column("data", sa.LargeBinary()),
        sa.Column(
            "author_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("hidden", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.CheckConstraint("kind IN ('document','book','video')", name="ck_resources_kind"),
        sa.CheckConstraint(
            "(kind = 'video' AND url IS NOT NULL AND data IS NULL)"
            " OR (kind <> 'video' AND data IS NOT NULL AND url IS NULL)",
            name="ck_resources_content",
        ),
    )
    op.create_index("ix_resources_level", "resources", ["level"])
    op.create_index("ix_resources_author_id", "resources", ["author_id"])


def downgrade() -> None:
    op.drop_table("resources")
    op.drop_column("users", "level")
