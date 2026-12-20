from datetime import datetime
from typing import Any

from sqlalchemy import (
    REAL,
    BigInteger,
    Boolean,
    CheckConstraint,
    Computed,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Text,
    text,
    true,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from gate_api.models.base import Base, created_at_column

SOURCES = ("photo", "video", "live", "manual")
ENTRY_TYPES = ("registered", "visitor", "unknown")
DECISIONS = ("allow", "check")
OUTCOMES = ("auto_allowed", "pending", "allowed", "turned_away", "unresolved")


class VisitPurpose(Base):
    __tablename__ = "visit_purposes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    label: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=true())
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")


class Entry(Base):
    """One vehicle passage. OCR output is never overwritten (architecture D11)."""

    __tablename__ = "entries"
    __table_args__ = (
        CheckConstraint("source IN ('photo', 'video', 'live', 'manual')", name="source"),
        CheckConstraint("entry_type IN ('registered', 'visitor', 'unknown')", name="entry_type"),
        CheckConstraint("decision IN ('allow', 'check')", name="decision"),
        CheckConstraint(
            "outcome IN ('auto_allowed', 'pending', 'allowed', 'turned_away', 'unresolved')",
            name="outcome",
        ),
        CheckConstraint("plate_format IN ('standard', 'bh', 'unknown')", name="plate_format"),
        Index("ix_entries_captured_at", text("captured_at DESC")),
        Index(
            "ix_entries_plate_trgm",
            "plate",
            postgresql_using="gin",
            postgresql_ops={"plate": "gin_trgm_ops"},
        ),
        Index("ix_entries_plate_captured_at", "plate", text("captured_at DESC")),
        Index(
            "ix_entries_pending",
            "captured_at",
            postgresql_where=text("outcome = 'pending'"),
        ),
        Index(
            "uq_entries_track_key",
            "track_key",
            unique=True,
            postgresql_where=text("track_key IS NOT NULL"),
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    captured_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    # Null for uploaded photos and manual entries.
    camera_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("cameras.id"))
    source: Mapped[str] = mapped_column(Text, nullable=False)
    track_key: Mapped[str | None] = mapped_column(Text)

    plate_raw: Mapped[str | None] = mapped_column(Text)
    plate_normalized: Mapped[str | None] = mapped_column(Text)
    plate_auto_corrected: Mapped[str | None] = mapped_column(Text)
    plate_guard_corrected: Mapped[str | None] = mapped_column(Text)
    plate: Mapped[str | None] = mapped_column(
        Text,
        Computed(
            "COALESCE(plate_guard_corrected, plate_auto_corrected, plate_normalized)",
            persisted=True,
        ),
    )
    corrections: Mapped[list[str] | None] = mapped_column(ARRAY(Text))
    plate_format: Mapped[str | None] = mapped_column(Text)
    format_valid: Mapped[bool | None] = mapped_column(Boolean)
    confidence: Mapped[float | None] = mapped_column(REAL())
    char_confidences: Mapped[list[float] | None] = mapped_column(ARRAY(REAL()))
    frames_used: Mapped[int | None] = mapped_column(Integer)

    vehicle_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("registered_vehicles.id"))
    suggested_vehicle_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("registered_vehicles.id")
    )
    entry_type: Mapped[str] = mapped_column(Text, nullable=False)
    decision: Mapped[str] = mapped_column(Text, nullable=False)
    decision_reason: Mapped[str] = mapped_column(Text, nullable=False)
    outcome: Mapped[str] = mapped_column(Text, nullable=False)
    purpose_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("visit_purposes.id"))
    purpose_note: Mapped[str | None] = mapped_column(Text)
    resolved_by: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("users.id"))
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    crop_path: Mapped[str | None] = mapped_column(Text)
    context_path: Mapped[str | None] = mapped_column(Text)
    model_version: Mapped[str | None] = mapped_column(Text)
    latency_ms: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    created_at: Mapped[datetime] = created_at_column()
