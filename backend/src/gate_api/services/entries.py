"""Entries: create from a read, correct the plate, resolve a Check (PRD G-1, G-3 to G-5).

Raw OCR output is never overwritten; corrections go in their own fields plus audit rows.
"""

import logging
from datetime import date, datetime, timedelta
from typing import Any

import numpy as np
from sqlalchemy import select
from sqlalchemy.orm import Session

from anpr_core.grammar import normalize, validate
from anpr_core.types import PlateBox, PlateRead
from gate_api.models import Entry, VisitPurpose
from gate_api.services import audit, decision, images, search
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


def _suggest(db: Session, entry: Entry, plate: str | None) -> None:
    """Near-match "Did you mean …?" for a Check with no registered vehicle (architecture §6).
    Only a hint for the guard: it never changes the decision, and an error only skips it."""
    entry.suggested_vehicle_id = None
    if entry.decision != "check" or entry.vehicle_id is not None or not plate:
        return
    try:
        with db.begin_nested():
            vehicle = search.suggest_vehicle(db, plate)
    except Exception:
        log.exception("Near-match suggestion failed; entry kept without one")
        return
    entry.suggested_vehicle_id = vehicle.id if vehicle else None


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
    crop_jpeg: bytes | None = None,
) -> Entry:
    """Decide and store one entry. Never raises for a bad read: it becomes a Check.

    The crop comes from ``read.crop`` or, for worker posts, from ``crop_jpeg``.
    """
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
        if crop_jpeg:
            entry.crop_path = images.save_jpeg(crop_jpeg, captured_at)
        elif read is not None and read.crop.size:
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
    _suggest(db, entry, read.plate if read else None)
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
    _suggest(db, entry, plate)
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


def read_from_worker(data: dict[str, Any]) -> PlateRead:
    """Rebuild a PlateRead from a worker post. Format validity is re-checked here: the API
    does not take the worker's word for it."""
    plate = data.get("corrected") or data.get("normalized") or ""
    fmt = validate(plate)
    return PlateRead(
        raw_text=data.get("raw_text", ""),
        normalized=data.get("normalized", ""),
        corrected=data.get("corrected"),
        corrections=list(data.get("corrections", [])),
        plate_format=fmt.plate_format,
        format_valid=bool(data.get("format_valid")) and fmt.format_valid,
        confidence=float(data.get("confidence", 0.0)),
        char_confidences=list(data.get("char_confidences", [])),
        box=PlateBox((0, 0, 0, 0), 0.0),
        crop=np.zeros((0, 0, 3), dtype=np.uint8),
        frames_used=int(data.get("frames_used", 1)),
        model_version=data.get("model_version", ""),
        latency_ms=dict(data.get("latency_ms", {})),
    )


def find_duplicate(
    db: Session, *, track_key: str, plate: str, captured_at: datetime, window_seconds: int
) -> Entry | None:
    """An existing entry for the same track (retry), or the same plate seen within the
    duplicate window (PRD R-10). Near-miss plates are never merged."""
    existing = db.scalar(select(Entry).where(Entry.track_key == track_key))
    if existing is not None or not plate:
        return existing
    window = timedelta(seconds=window_seconds)
    return db.scalar(
        select(Entry)
        .where(
            Entry.plate == plate,
            Entry.captured_at >= captured_at - window,
            Entry.captured_at <= captured_at + window,
        )
        .order_by(Entry.captured_at.desc())
        .limit(1)
    )


def create_from_worker(
    db: Session,
    data: dict[str, Any],
    crop_jpeg: bytes | None,
    *,
    today: date,
    window_seconds: int,
) -> tuple[Entry, bool]:
    """Store a worker read unless it duplicates one. Returns (entry, created)."""
    read = read_from_worker(data)
    duplicate = find_duplicate(
        db,
        track_key=data["track_key"],
        plate=read.plate,
        captured_at=data["captured_at"],
        window_seconds=window_seconds,
    )
    if duplicate is not None:
        log.info("Skipped duplicate read %s (entry %s)", data["track_key"], duplicate.id)
        return duplicate, False
    source = "live" if data.get("source") == "live" else "video"
    entry = create_from_read(
        db,
        read,
        source=source,
        captured_at=data["captured_at"],
        today=today,
        camera_id=data["camera_id"],
        track_key=data["track_key"],
        model_version=read.model_version,
        crop_jpeg=crop_jpeg,
    )
    return entry, True


def create_manual(
    db: Session,
    raw_plate: str,
    *,
    actor_id: int,
    today: date,
    now: datetime,
    ip: str | None = None,
) -> Entry:
    """Guard-typed plate for a vehicle the camera could not read (PRD G-7). Treated like a
    guard correction: Allow only on an exact match with an active registered vehicle."""
    plate = normalize(raw_plate)
    if not plate or len(plate) > 11:
        raise EntryError("Type the plate number (letters and digits only)", "plate")
    entry = Entry(captured_at=now, source="manual", plate_guard_corrected=plate, frames_used=0)
    result = decision.safe_decide(
        None, plate, DbRegistry(db), confidence_threshold(db), today, guard_corrected=True
    )
    _apply(entry, result)
    entry.outcome = result.outcome
    _suggest(db, entry, plate)
    db.add(entry)
    db.flush()
    db.refresh(entry)
    audit.record(
        db,
        "entry.manual",
        user_id=actor_id,
        entity="entry",
        entity_id=entry.id,
        after=snapshot(entry),
        ip=ip,
    )
    return entry


def mark_unresolved(db: Session, *, now: datetime, after_minutes: int) -> list[Entry]:
    """Pending Checks older than ``after_minutes`` become ``unresolved`` (the vehicle went
    through without the guard recording a decision). Returns the changed entries."""
    cutoff = now - timedelta(minutes=after_minutes)
    stale = list(
        db.scalars(select(Entry).where(Entry.outcome == "pending", Entry.captured_at < cutoff))
    )
    for entry in stale:
        entry.outcome = "unresolved"
    if stale:
        db.flush()
        audit.record(
            db,
            "entry.unresolved",
            entity="entry",
            after={"ids": [e.id for e in stale], "after_minutes": after_minutes},
        )
    return stale
