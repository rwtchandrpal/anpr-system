"""Entries: create from a read, correct the plate, resolve a Check (PRD G-1, G-3 to G-5).

Raw OCR output is never overwritten; corrections go in their own fields plus audit rows.
"""

import logging
from datetime import date, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from anpr_core.grammar import normalize
from anpr_core.types import PlateRead
from gate_api.models import Entry, VisitPurpose
from gate_api.services import audit, decision, images
from gate_api.services.registry import DbRegistry
from gate_api.services.settings import confidence_threshold

log = logging.getLogger(__name__)


class EntryError(ValueError):
    """A request that breaks an entry rule. ``field`` names the input at fault, if any."""

    def __init__(self, message: str, field: str | None = None, *, conflict: bool = False):
        super().__init__(message)
        self.field = field
        self.conflict = conflict


def _apply(entry: Entry, result: decision.Decision) -> None:
    entry.decision = result.decision
    entry.decision_reason = result.reason
    entry.entry_type = result.entry_type
    entry.vehicle_id = result.vehicle_id


def create_from_read(
    db: Session,
    read: PlateRead | None,
    *,
    source: str,
    captured_at: datetime,
    today: date,
    camera_id: int | None = None,
    track_key: str | None = None,
    model_version: str | None = None,
) -> Entry:
    """Decide and store one entry. Never raises for a bad read: it becomes a Check."""
    entry = Entry(
        captured_at=captured_at,
        source=source,
        camera_id=camera_id,
        track_key=track_key,
        frames_used=1,
        model_version=model_version,
    )
    if read is not None:
        entry.plate_raw = read.raw_text
        entry.plate_normalized = read.normalized
        entry.plate_auto_corrected = read.corrected
        entry.corrections = list(read.corrections)
        entry.plate_format = read.plate_format
        entry.format_valid = read.format_valid
        entry.confidence = read.confidence
        entry.char_confidences = list(read.char_confidences)
        entry.frames_used = read.frames_used
        entry.model_version = read.model_version
        entry.latency_ms = dict(read.latency_ms)
        try:
            entry.crop_path = images.save_crop(read.crop, captured_at)
        except Exception:
            log.exception("Could not save crop; entry is kept without an image")

    try:
        threshold = confidence_threshold(db)
        result = decision.safe_decide(
            read, read.plate if read else None, DbRegistry(db), threshold, today
        )
    except Exception:
        log.exception("Decision setup failed")
        result = decision.system_error()
    _apply(entry, result)
    entry.outcome = result.outcome
    db.add(entry)
    db.flush()
    return entry


def create_system_error(
    db: Session, *, source: str, captured_at: datetime, model_version: str | None = None
) -> Entry:
    """Recognition itself failed: store a Check SYSTEM_ERROR entry (fail to Check)."""
    result = decision.system_error()
    entry = Entry(
        captured_at=captured_at,
        source=source,
        model_version=model_version,
        outcome=result.outcome,
    )
    _apply(entry, result)
    db.add(entry)
    db.flush()
    return entry


def snapshot(entry: Entry) -> dict[str, Any]:
    return {
        "plate": entry.plate,
        "plate_guard_corrected": entry.plate_guard_corrected,
        "decision": entry.decision,
        "decision_reason": entry.decision_reason,
        "vehicle_id": entry.vehicle_id,
        "outcome": entry.outcome,
        "purpose_id": entry.purpose_id,
        "purpose_note": entry.purpose_note,
    }


def correct_plate(
    db: Session,
    entry: Entry,
    raw_plate: str,
    *,
    actor_id: int,
    today: date,
    ip: str | None = None,
) -> Entry:
    """Store a human-typed plate and re-run the decision rule on it."""
    plate = normalize(raw_plate)
    if not plate or len(plate) > 11:
        raise EntryError("Type the plate number (letters and digits only)", "plate")
    before = snapshot(entry)
    entry.plate_guard_corrected = plate
    result = decision.safe_decide(
        entry, plate, DbRegistry(db), confidence_threshold(db), today, guard_corrected=True
    )
    _apply(entry, result)
    if entry.outcome in ("pending", "auto_allowed"):
        entry.outcome = result.outcome
    db.flush()
    db.refresh(entry)  # reload the generated plate column
    audit.record(
        db,
        "entry.correct_plate",
        user_id=actor_id,
        entity="entry",
        entity_id=entry.id,
        before=before,
        after=snapshot(entry),
        ip=ip,
    )
    return entry


def resolve(
    db: Session,
    entry: Entry,
    *,
    outcome: str,
    purpose_id: int | None,
    purpose_note: str | None,
    actor_id: int,
    now: datetime,
    ip: str | None = None,
) -> Entry:
    """Record the guard's call on a Check: allowed (with purpose for visitors) or turned away."""
    if entry.decision != "check":
        raise EntryError("Only Check entries need resolving", conflict=True)
    if purpose_id is not None:
        purpose = db.get(VisitPurpose, purpose_id)
        if purpose is None or not purpose.is_active:
            raise EntryError("Pick a purpose from the list", "purpose_id")
    if outcome == "allowed" and entry.entry_type != "registered" and purpose_id is None:
        raise EntryError("Pick the visitor's purpose", "purpose_id")
    before = snapshot(entry)
    entry.outcome = outcome
    entry.purpose_id = purpose_id
    entry.purpose_note = (purpose_note or "").strip() or None
    entry.resolved_by = actor_id
    entry.resolved_at = now
    db.flush()
    audit.record(
        db,
        "entry.resolve",
        user_id=actor_id,
        entity="entry",
        entity_id=entry.id,
        before=before,
        after=snapshot(entry),
        ip=ip,
    )
    return entry


def active_purposes(db: Session) -> list[VisitPurpose]:
    return list(
        db.scalars(
            select(VisitPurpose)
            .where(VisitPurpose.is_active)
            .order_by(VisitPurpose.sort_order, VisitPurpose.id)
        )
    )
