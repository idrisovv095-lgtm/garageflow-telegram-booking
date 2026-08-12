"""Add customer vehicle and contact details."""

import sqlalchemy as sa
from alembic import op

revision = "20260812_02"
down_revision = "20260812_01"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("bookings", sa.Column("customer_phone", sa.String(32), nullable=True))
    op.add_column("bookings", sa.Column("vehicle", sa.String(120), nullable=True))
    op.add_column("bookings", sa.Column("license_plate", sa.String(20), nullable=True))


def downgrade() -> None:
    op.drop_column("bookings", "license_plate")
    op.drop_column("bookings", "vehicle")
    op.drop_column("bookings", "customer_phone")
