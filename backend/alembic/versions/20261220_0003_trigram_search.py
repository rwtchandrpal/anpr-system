"""pg_trgm and trigram indexes on entry and vehicle plates (ADM-01).

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-20
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")
    op.create_index(
        "ix_entries_plate_trgm",
        "entries",
        ["plate"],
        postgresql_using="gin",
        postgresql_ops={"plate": "gin_trgm_ops"},
    )
    op.create_index(
        "ix_registered_vehicles_plate_trgm",
        "registered_vehicles",
        ["plate"],
        postgresql_using="gin",
        postgresql_ops={"plate": "gin_trgm_ops"},
    )


def downgrade() -> None:
    op.drop_index("ix_registered_vehicles_plate_trgm", table_name="registered_vehicles")
    op.drop_index("ix_entries_plate_trgm", table_name="entries")
    # The extension is left installed: other objects may use it.
