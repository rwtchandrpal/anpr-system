"""Cameras table (VID-08) and the entries.camera_id foreign key.

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-20 15:31:26.578825
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "cameras",
        sa.Column("id", sa.Integer(), autoincrement=False, nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("source", sa.Text(), nullable=True),
        sa.Column("last_heartbeat_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("fps", sa.REAL(), nullable=True),
        sa.Column("queue_size", sa.Integer(), nullable=True),
        sa.Column("worker_run_id", sa.Text(), nullable=True),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_cameras")),
    )
    op.create_foreign_key(
        op.f("fk_entries_camera_id_cameras"), "entries", "cameras", ["camera_id"], ["id"]
    )


def downgrade() -> None:
    op.drop_constraint(op.f("fk_entries_camera_id_cameras"), "entries", type_="foreignkey")
    op.drop_table("cameras")
