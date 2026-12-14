"""Utilisateurs, sessions, liens parent-enfant et journal d'audit.

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-14
"""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def timestamp(name: str, *, default_now: bool = True) -> sa.Column:
    default = sa.func.now() if default_now else None
    return sa.Column(name, sa.DateTime(timezone=True), server_default=default, nullable=False)


def user_fk(name: str, *, ondelete: str = "CASCADE", **kwargs: object) -> sa.Column:
    return sa.Column(name, sa.Uuid(), sa.ForeignKey("users.id", ondelete=ondelete), **kwargs)


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("email", sa.String(254), unique=True),
        sa.Column("username", sa.String(32), unique=True),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("full_name", sa.String(120), nullable=False),
        sa.Column("role", sa.String(20), nullable=False),
        sa.Column("birth_date", sa.Date()),
        sa.Column("locale", sa.String(2), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        timestamp("created_at"),
        sa.CheckConstraint(
            "role IN ('super_admin','admin','teacher','student','parent')", name="role"
        ),
        sa.CheckConstraint("email IS NOT NULL OR username IS NOT NULL", name="identifier"),
    )
    op.create_index("ix_users_role", "users", ["role"])
    op.create_table(
        "auth_sessions",
        sa.Column("id", sa.Uuid(), primary_key=True),
        user_fk("user_id", nullable=False),
        sa.Column("token_hash", sa.String(64), nullable=False, unique=True),
        sa.Column("csrf_token", sa.String(64), nullable=False),
        timestamp("expires_at", default_now=False),
        timestamp("created_at"),
    )
    op.create_index("ix_auth_sessions_user_id", "auth_sessions", ["user_id"])
    op.create_table(
        "parent_links",
        user_fk("parent_id", primary_key=True),
        user_fk("child_id", primary_key=True),
    )
    op.create_index("ix_parent_links_child_id", "parent_links", ["child_id"])
    op.create_table(
        "audit_logs",
        sa.Column("id", sa.Integer(), primary_key=True),
        user_fk("actor_id", ondelete="SET NULL"),
        sa.Column("action", sa.String(60), nullable=False),
        sa.Column("target", sa.String(80)),
        sa.Column("ip", sa.String(45)),
        timestamp("created_at"),
    )


def downgrade() -> None:
    for table in ("audit_logs", "parent_links", "auth_sessions", "users"):
        op.drop_table(table)
