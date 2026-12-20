"""Core tables (architecture §7.2), default visit purposes, append-only audit log.

Revision ID: 0001
Revises:
Create Date: 2026-12-20 12:29:21.520986
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

DEFAULT_PURPOSES = ["Admission office", "Department visit", "Delivery", "Event", "Other"]


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("username", sa.Text(), nullable=False),
        sa.Column("password_hash", sa.Text(), nullable=False),
        sa.Column("display_name", sa.Text(), nullable=True),
        sa.Column("role", sa.Text(), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("role IN ('guard', 'admin')", name=op.f("ck_users_role")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_users")),
        sa.UniqueConstraint("username", name=op.f("uq_users_username")),
    )
    op.create_table(
        "visit_purposes",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("label", sa.Text(), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("sort_order", sa.Integer(), server_default="0", nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_visit_purposes")),
        sa.UniqueConstraint("label", name=op.f("uq_visit_purposes_label")),
    )
    op.create_table(
        "audit_log",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column(
            "at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.Column("user_id", sa.BigInteger(), nullable=True),
        sa.Column("action", sa.Text(), nullable=False),
        sa.Column("entity", sa.Text(), nullable=True),
        sa.Column("entity_id", sa.Text(), nullable=True),
        sa.Column("before", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("after", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("ip", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name=op.f("fk_audit_log_user_id_users")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_audit_log")),
    )
    op.create_index(op.f("ix_audit_log_at"), "audit_log", ["at"], unique=False)
    op.create_table(
        "registered_vehicles",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("plate", sa.Text(), nullable=False),
        sa.Column("owner_name", sa.Text(), nullable=False),
        sa.Column("category", sa.Text(), nullable=False),
        sa.Column("department", sa.Text(), nullable=True),
        sa.Column("valid_until", sa.Date(), nullable=True),
        sa.Column("status", sa.Text(), server_default="active", nullable=False),
        sa.Column("block_reason", sa.Text(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("created_by", sa.BigInteger(), nullable=True),
        sa.CheckConstraint(
            "category IN ('staff', 'student', 'other')",
            name=op.f("ck_registered_vehicles_category"),
        ),
        sa.CheckConstraint(
            "plate ~ '^[A-Z0-9]{4,11}$'", name=op.f("ck_registered_vehicles_plate_format")
        ),
        sa.CheckConstraint(
            "status IN ('active', 'inactive', 'blocked')",
            name=op.f("ck_registered_vehicles_status"),
        ),
        sa.ForeignKeyConstraint(
            ["created_by"], ["users.id"], name=op.f("fk_registered_vehicles_created_by_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_registered_vehicles")),
        sa.UniqueConstraint("plate", name=op.f("uq_registered_vehicles_plate")),
    )
    op.create_table(
        "sessions",
        sa.Column("id", sa.Text(), nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ip", sa.Text(), nullable=True),
        sa.Column("user_agent", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name=op.f("fk_sessions_user_id_users"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_sessions")),
    )
    op.create_index(op.f("ix_sessions_user_id"), "sessions", ["user_id"], unique=False)
    op.create_table(
        "settings",
        sa.Column("key", sa.Text(), nullable=False),
        sa.Column("value", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("updated_by", sa.BigInteger(), nullable=True),
        sa.ForeignKeyConstraint(
            ["updated_by"], ["users.id"], name=op.f("fk_settings_updated_by_users")
        ),
        sa.PrimaryKeyConstraint("key", name=op.f("pk_settings")),
    )
    op.create_table(
        "entries",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("captured_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("camera_id", sa.Integer(), nullable=True),
        sa.Column("source", sa.Text(), nullable=False),
        sa.Column("track_key", sa.Text(), nullable=True),
        sa.Column("plate_raw", sa.Text(), nullable=True),
        sa.Column("plate_normalized", sa.Text(), nullable=True),
        sa.Column("plate_auto_corrected", sa.Text(), nullable=True),
        sa.Column("plate_guard_corrected", sa.Text(), nullable=True),
        sa.Column(
            "plate",
            sa.Text(),
            sa.Computed(
                "COALESCE(plate_guard_corrected, plate_auto_corrected, plate_normalized)",
                persisted=True,
            ),
            nullable=True,
        ),
        sa.Column("corrections", postgresql.ARRAY(sa.Text()), nullable=True),
        sa.Column("plate_format", sa.Text(), nullable=True),
        sa.Column("format_valid", sa.Boolean(), nullable=True),
        sa.Column("confidence", sa.REAL(), nullable=True),
        sa.Column("char_confidences", postgresql.ARRAY(sa.REAL()), nullable=True),
        sa.Column("frames_used", sa.Integer(), nullable=True),
        sa.Column("vehicle_id", sa.BigInteger(), nullable=True),
        sa.Column("suggested_vehicle_id", sa.BigInteger(), nullable=True),
        sa.Column("entry_type", sa.Text(), nullable=False),
        sa.Column("decision", sa.Text(), nullable=False),
        sa.Column("decision_reason", sa.Text(), nullable=False),
        sa.Column("outcome", sa.Text(), nullable=False),
        sa.Column("purpose_id", sa.Integer(), nullable=True),
        sa.Column("purpose_note", sa.Text(), nullable=True),
        sa.Column("resolved_by", sa.BigInteger(), nullable=True),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("crop_path", sa.Text(), nullable=True),
        sa.Column("context_path", sa.Text(), nullable=True),
        sa.Column("model_version", sa.Text(), nullable=True),
        sa.Column("latency_ms", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("decision IN ('allow', 'check')", name=op.f("ck_entries_decision")),
        sa.CheckConstraint(
            "entry_type IN ('registered', 'visitor', 'unknown')", name=op.f("ck_entries_entry_type")
        ),
        sa.CheckConstraint(
            "outcome IN ('auto_allowed', 'pending', 'allowed', 'turned_away', 'unresolved')",
            name=op.f("ck_entries_outcome"),
        ),
        sa.CheckConstraint(
            "plate_format IN ('standard', 'bh', 'unknown')", name=op.f("ck_entries_plate_format")
        ),
        sa.CheckConstraint(
            "source IN ('photo', 'video', 'live', 'manual')", name=op.f("ck_entries_source")
        ),
        sa.ForeignKeyConstraint(
            ["purpose_id"], ["visit_purposes.id"], name=op.f("fk_entries_purpose_id_visit_purposes")
        ),
        sa.ForeignKeyConstraint(
            ["resolved_by"], ["users.id"], name=op.f("fk_entries_resolved_by_users")
        ),
        sa.ForeignKeyConstraint(
            ["suggested_vehicle_id"],
            ["registered_vehicles.id"],
            name=op.f("fk_entries_suggested_vehicle_id_registered_vehicles"),
        ),
        sa.ForeignKeyConstraint(
            ["vehicle_id"],
            ["registered_vehicles.id"],
            name=op.f("fk_entries_vehicle_id_registered_vehicles"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_entries")),
    )
    op.create_index(
        "ix_entries_captured_at", "entries", [sa.literal_column("captured_at DESC")], unique=False
    )
    op.create_index(
        "ix_entries_pending",
        "entries",
        ["captured_at"],
        unique=False,
        postgresql_where=sa.text("outcome = 'pending'"),
    )
    op.create_index(
        "ix_entries_plate_captured_at",
        "entries",
        ["plate", sa.literal_column("captured_at DESC")],
        unique=False,
    )
    op.create_index(
        "uq_entries_track_key",
        "entries",
        ["track_key"],
        unique=True,
        postgresql_where=sa.text("track_key IS NOT NULL"),
    )

    # The audit log is append-only: block UPDATE and DELETE at the database level.
    op.execute(
        """
        CREATE FUNCTION audit_log_append_only() RETURNS trigger AS $$
        BEGIN
            RAISE EXCEPTION 'audit_log is append-only';
        END;
        $$ LANGUAGE plpgsql;
        """
    )
    op.execute(
        "CREATE TRIGGER audit_log_append_only BEFORE UPDATE OR DELETE ON audit_log "
        "FOR EACH ROW EXECUTE FUNCTION audit_log_append_only()"
    )

    purposes = sa.table(
        "visit_purposes",
        sa.column("label", sa.Text),
        sa.column("sort_order", sa.Integer),
    )
    op.bulk_insert(
        purposes,
        [{"label": label, "sort_order": i} for i, label in enumerate(DEFAULT_PURPOSES, start=1)],
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER audit_log_append_only ON audit_log")
    op.execute("DROP FUNCTION audit_log_append_only()")
    op.drop_index(
        "uq_entries_track_key",
        table_name="entries",
        postgresql_where=sa.text("track_key IS NOT NULL"),
    )
    op.drop_index("ix_entries_plate_captured_at", table_name="entries")
    op.drop_index(
        "ix_entries_pending", table_name="entries", postgresql_where=sa.text("outcome = 'pending'")
    )
    op.drop_index("ix_entries_captured_at", table_name="entries")
    op.drop_table("entries")
    op.drop_table("settings")
    op.drop_index(op.f("ix_sessions_user_id"), table_name="sessions")
    op.drop_table("sessions")
    op.drop_table("registered_vehicles")
    op.drop_index(op.f("ix_audit_log_at"), table_name="audit_log")
    op.drop_table("audit_log")
    op.drop_table("visit_purposes")
    op.drop_table("users")
