"""Initial booking schema."""

import sqlalchemy as sa
from alembic import op

revision = "20260812_01"
down_revision = None
branch_labels = None
depends_on = None

booking_status = sa.Enum("confirmed", "cancelled", "completed", name="booking_status")


def upgrade() -> None:
    op.create_table(
        "services",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("description", sa.Text()),
        sa.Column("duration_minutes", sa.Integer(), nullable=False, server_default="60"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.UniqueConstraint("name", name="uq_services_name"),
    )
    op.create_index("ix_services_is_active", "services", ["is_active"])
    op.create_table(
        "time_slots",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "service_id",
            sa.Integer(),
            sa.ForeignKey("services.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("capacity", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    op.create_index("ix_time_slots_service_id", "time_slots", ["service_id"])
    op.create_index("ix_time_slots_starts_at", "time_slots", ["starts_at"])
    op.create_index("ix_time_slots_is_active", "time_slots", ["is_active"])
    op.create_table(
        "bookings",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "slot_id",
            sa.Integer(),
            sa.ForeignKey("time_slots.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("telegram_user_id", sa.BigInteger(), nullable=False),
        sa.Column("customer_name", sa.String(160), nullable=False),
        sa.Column("customer_username", sa.String(64)),
        sa.Column("status", booking_status, nullable=False, server_default="confirmed"),
        sa.Column("reminder_sent", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    for column in ("slot_id", "telegram_user_id", "status", "reminder_sent"):
        op.create_index(f"ix_bookings_{column}", "bookings", [column])


def downgrade() -> None:
    op.drop_table("bookings")
    op.drop_table("time_slots")
    op.drop_table("services")
