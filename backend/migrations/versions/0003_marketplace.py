"""Profils enseignants, créneaux, réservations, avis et notifications.

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-14
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def timestamp(name: str, *, default_now: bool = False, nullable: bool = False) -> sa.Column:
    default = sa.func.now() if default_now else None
    return sa.Column(name, sa.DateTime(timezone=True), server_default=default, nullable=nullable)


def fk(name: str, target: str, **kwargs: object) -> sa.Column:
    return sa.Column(name, sa.Uuid(), sa.ForeignKey(target, ondelete="CASCADE"), **kwargs)


def strings(name: str, length: int) -> sa.Column:
    return sa.Column(name, postgresql.ARRAY(sa.String(length)), nullable=False)


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS btree_gist")
    op.create_table(
        "teacher_profiles",
        fk("user_id", "users.id", primary_key=True),
        sa.Column("headline", sa.String(120), nullable=False),
        sa.Column("bio", sa.Text(), nullable=False),
        sa.Column("diplomas", sa.Text(), nullable=False),
        sa.Column("experience_years", sa.Integer(), nullable=False),
        strings("subjects", 32),
        strings("levels", 8),
        strings("languages", 2),
        sa.Column("price_millimes", sa.Integer(), nullable=False),
        sa.Column("mode", sa.String(10), nullable=False),
        sa.Column("governorate", sa.String(32)),
        sa.Column("video_url", sa.String(300)),
        sa.Column("status", sa.String(10), nullable=False),
        timestamp("updated_at", default_now=True),
        sa.CheckConstraint("status IN ('pending','approved','rejected')", name="status"),
        sa.CheckConstraint("price_millimes >= 0", name="price"),
    )
    op.create_index("ix_teacher_profiles_status", "teacher_profiles", ["status"])
    op.create_table(
        "teacher_slots",
        sa.Column("id", sa.Uuid(), primary_key=True),
        fk("teacher_id", "users.id", nullable=False),
        timestamp("starts_at"),
        timestamp("ends_at"),
        sa.Column("capacity", sa.Integer(), nullable=False),
        sa.Column("mode", sa.String(10), nullable=False),
        timestamp("cancelled_at", nullable=True),
        sa.CheckConstraint("ends_at > starts_at", name="order"),
        sa.CheckConstraint("capacity BETWEEN 1 AND 30", name="capacity"),
    )
    op.create_index("ix_teacher_slots_teacher_id", "teacher_slots", ["teacher_id"])
    op.create_index("ix_teacher_slots_starts_at", "teacher_slots", ["starts_at"])
    op.execute(
        "ALTER TABLE teacher_slots ADD CONSTRAINT ex_teacher_slots_overlap EXCLUDE USING gist "
        "(teacher_id WITH =, tstzrange(starts_at, ends_at) WITH &&) WHERE (cancelled_at IS NULL)"
    )
    op.create_table(
        "bookings",
        sa.Column("id", sa.Uuid(), primary_key=True),
        fk("slot_id", "teacher_slots.id", nullable=False),
        fk("student_id", "users.id", nullable=False),
        sa.Column("status", sa.String(10), nullable=False),
        sa.Column("price_millimes", sa.Integer(), nullable=False),
        timestamp("created_at", default_now=True),
        sa.CheckConstraint("status IN ('pending','confirmed','cancelled')", name="status"),
    )
    op.create_index("ix_bookings_slot_id", "bookings", ["slot_id"])
    op.create_index("ix_bookings_student_id", "bookings", ["student_id"])
    op.create_index(
        "uq_bookings_active",
        "bookings",
        ["slot_id", "student_id"],
        unique=True,
        postgresql_where=sa.text("status <> 'cancelled'"),
    )
    op.create_table(
        "reviews",
        fk("booking_id", "bookings.id", primary_key=True),
        sa.Column("rating", sa.Integer(), nullable=False),
        sa.Column("comment", sa.Text(), nullable=False),
        timestamp("created_at", default_now=True),
        sa.CheckConstraint("rating BETWEEN 1 AND 5", name="rating"),
    )
    op.create_table(
        "notifications",
        sa.Column("id", sa.Integer(), primary_key=True),
        fk("user_id", "users.id", nullable=False),
        sa.Column("type", sa.String(40), nullable=False),
        sa.Column("params", postgresql.JSONB(), nullable=False),
        timestamp("read_at", nullable=True),
        timestamp("created_at", default_now=True),
    )
    op.create_index("ix_notifications_user_id", "notifications", ["user_id"])


def downgrade() -> None:
    for table in (
        "notifications",
        "reviews",
        "bookings",
        "teacher_slots",
        "teacher_profiles",
    ):
        op.drop_table(table)
