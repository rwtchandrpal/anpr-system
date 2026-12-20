from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Query, Request, status
from fastapi.responses import FileResponse, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from gate_api import security
from gate_api.models import Entry, RegisteredVehicle, User, VisitPurpose
from gate_api.routers.audit_log import entity_trail
from gate_api.routers.errors import field_error
from gate_api.schemas.admin import EntryDetail
from gate_api.schemas.entries import (
    EntryOut,
    EntryPage,
    PlateCorrection,
    Resolution,
    VehicleSummary,
)
from gate_api.schemas.worker import ManualEntry
from gate_api.security import DB, AdminUser, CurrentUser
from gate_api.services import audit, images, search
from gate_api.services import entries as entry_service
from gate_api.services.csvout import to_csv
from gate_api.services.events import bus
from gate_api.timeutil import local_day_bounds, local_today, now_utc

router = APIRouter(prefix="/entries", tags=["entries"])


def entry_out(db: Session, entry: Entry) -> EntryOut:
    def vehicle(vid: int | None) -> VehicleSummary | None:
        v = db.get(RegisteredVehicle, vid) if vid else None
        return VehicleSummary.model_validate(v) if v else None

    data = {c: getattr(entry, c) for c in EntryOut.model_fields if hasattr(Entry, c)}
    data["vehicle"] = vehicle(entry.vehicle_id)
    data["suggested_vehicle"] = vehicle(entry.suggested_vehicle_id)
    data["has_crop"] = bool(entry.crop_path)
    return EntryOut.model_validate(data)


def get_visible_entry(db: Session, entry_id: int, user: User) -> Entry:
    """The entry if this user may see it. Guards see only today's entries (404 otherwise)."""
    entry = db.get(Entry, entry_id)
    if entry is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Entry not found")
    if user.role != "admin":
        start, end = local_day_bounds(local_today())
        if not (start <= entry.captured_at < end):
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Entry not found")
    return entry


def _filtered(
    user: User,
    date_from: date | None,
    date_to: date | None,
    entry_type: str | None,
    decision: str | None,
    outcome: str | None,
):
    query = select(Entry)
    if user.role != "admin":
        date_from = date_to = local_today()
    if date_from:
        query = query.where(Entry.captured_at >= local_day_bounds(date_from)[0])
    if date_to:
        query = query.where(Entry.captured_at < local_day_bounds(date_to)[1])
    if entry_type:
        query = query.where(Entry.entry_type == entry_type)
    if decision:
        query = query.where(Entry.decision == decision)
    if outcome:
        query = query.where(Entry.outcome == outcome)
    return query


Q = Annotated[str | None, Query(max_length=40)]
From = Annotated[date | None, Query(alias="from")]
To = Annotated[date | None, Query(alias="to")]
EntryType = Literal["registered", "visitor", "unknown"] | None
Decision = Literal["allow", "check"] | None


@router.get("")
def list_entries(
    request: Request,
    db: DB,
    user: CurrentUser,
    q: Q = None,
    date_from: From = None,
    date_to: To = None,
    entry_type: EntryType = None,
    decision: Decision = None,
    outcome: str | None = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> EntryPage:
    """Latest first. Guards always get today only; admins may filter by date range.
    ``q`` searches plates: exact, then partial (3+ characters), then fuzzy (PRD A-4)."""
    query = _filtered(user, date_from, date_to, entry_type, decision, outcome)
    found = search.search_entries(db, query, q, limit=limit, offset=offset)
    if q and q.strip():
        audit.record(
            db,
            "entry.search",
            user_id=user.id,
            entity="entry",
            after={"q": q, "match": found.match, "results": found.total},
            ip=security.client_ip(request),
        )
        db.commit()
    return EntryPage(
        items=[entry_out(db, e) for e in found.entries], total=found.total, match=found.match
    )


EXPORT_LIMIT = 10_000
EXPORT_COLUMNS = [
    "id",
    "captured_at",
    "source",
    "camera_id",
    "plate",
    "entry_type",
    "decision",
    "decision_reason",
    "outcome",
    "owner_name",
    "purpose",
    "purpose_note",
    "resolved_at",
]
READ_COLUMNS = [
    "plate_raw",
    "plate_normalized",
    "plate_auto_corrected",
    "plate_guard_corrected",
    "corrections",
    "plate_format",
    "format_valid",
    "confidence",
    "frames_used",
    "model_version",
]


@router.get("/export.csv")
def export_entries(
    request: Request,
    db: DB,
    admin: AdminUser,
    q: Q = None,
    date_from: From = None,
    date_to: To = None,
    entry_type: EntryType = None,
    decision: Decision = None,
    outcome: str | None = None,
    include_reads: bool = False,
) -> Response:
    """The current search as CSV (PRD A-8), newest first, up to 10,000 rows.
    ``include_reads`` adds the OCR fields, for picking training samples (A-6)."""
    query = _filtered(admin, date_from, date_to, entry_type, decision, outcome)
    found = search.search_entries(db, query, q, limit=EXPORT_LIMIT, offset=0)
    purposes = {p.id: p.label for p in db.scalars(select(VisitPurpose))}
    owners = {
        v.id: v.owner_name
        for v in db.scalars(
            select(RegisteredVehicle).where(
                RegisteredVehicle.id.in_({e.vehicle_id for e in found.entries if e.vehicle_id})
            )
        )
    }
    columns = EXPORT_COLUMNS + (READ_COLUMNS if include_reads else [])

    def row(e: Entry) -> list:
        values = {c: getattr(e, c) for c in columns if c not in ("owner_name", "purpose")}
        values["captured_at"] = e.captured_at.isoformat()
        values["resolved_at"] = e.resolved_at.isoformat() if e.resolved_at else None
        values["owner_name"] = owners.get(e.vehicle_id)
        values["purpose"] = purposes.get(e.purpose_id)
        return [values[c] for c in columns]

    audit.record(
        db,
        "entry.export",
        user_id=admin.id,
        entity="entry",
        after={
            "q": q,
            "rows": len(found.entries),
            "include_reads": include_reads,
            "from": str(date_from) if date_from else None,
            "to": str(date_to) if date_to else None,
        },
        ip=security.client_ip(request),
    )
    db.commit()
    return Response(
        to_csv(columns, (row(e) for e in found.entries)),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="entries.csv"'},
    )


@router.get("/{entry_id}")
def get_entry(entry_id: int, db: DB, user: CurrentUser) -> EntryDetail:
    """Admins also get the entry's audit trail (corrections, resolution, image views)."""
    out = entry_out(db, get_visible_entry(db, entry_id, user))
    trail = entity_trail(db, "entry", entry_id) if user.role == "admin" else None
    return EntryDetail(**out.model_dump(), audit=trail)


def publish(event: str, out: EntryOut) -> EntryOut:
    """Tell open screens about a new or changed entry (SSE), then return it."""
    bus.publish(event, out.model_dump(mode="json"))
    return out


@router.post("/manual", status_code=status.HTTP_201_CREATED)
def manual_entry(body: ManualEntry, request: Request, db: DB, user: CurrentUser) -> EntryOut:
    """Guard types the plate of a vehicle the camera missed (PRD G-7)."""
    try:
        entry = entry_service.create_manual(
            db,
            body.plate,
            actor_id=user.id,
            today=local_today(),
            now=now_utc(),
            ip=security.client_ip(request),
        )
    except entry_service.EntryError as exc:
        raise _entry_error(exc) from exc
    db.commit()
    return publish("entry.created", entry_out(db, entry))


def _entry_error(exc: entry_service.EntryError) -> HTTPException:
    if exc.field:
        return field_error(exc.field, str(exc))
    return HTTPException(status.HTTP_409_CONFLICT if exc.conflict else 400, str(exc))


@router.patch("/{entry_id}/plate")
def correct_plate(
    entry_id: int, body: PlateCorrection, request: Request, db: DB, user: CurrentUser
) -> EntryOut:
    entry = get_visible_entry(db, entry_id, user)
    try:
        entry_service.correct_plate(
            db,
            entry,
            body.plate,
            actor_id=user.id,
            today=local_today(),
            ip=security.client_ip(request),
        )
    except entry_service.EntryError as exc:
        raise _entry_error(exc) from exc
    db.commit()
    return publish("entry.updated", entry_out(db, entry))


@router.post("/{entry_id}/resolve")
def resolve_entry(
    entry_id: int, body: Resolution, request: Request, db: DB, user: CurrentUser
) -> EntryOut:
    entry = get_visible_entry(db, entry_id, user)
    try:
        entry_service.resolve(
            db,
            entry,
            outcome=body.outcome,
            purpose_id=body.purpose_id,
            purpose_note=body.purpose_note,
            actor_id=user.id,
            now=now_utc(),
            ip=security.client_ip(request),
        )
    except entry_service.EntryError as exc:
        raise _entry_error(exc) from exc
    db.commit()
    return publish("entry.updated", entry_out(db, entry))


@router.get("/{entry_id}/crop")
def get_crop(entry_id: int, request: Request, db: DB, user: CurrentUser) -> FileResponse:
    entry = get_visible_entry(db, entry_id, user)
    missing = HTTPException(status.HTTP_404_NOT_FOUND, "No image for this entry")
    if not entry.crop_path:
        raise missing
    try:
        path = images.resolve(entry.crop_path)
    except ValueError as exc:
        raise missing from exc
    if not path.is_file():
        raise missing
    audit.record(
        db,
        "image.view",
        user_id=user.id,
        entity="entry",
        entity_id=entry.id,
        ip=security.client_ip(request),
    )
    db.commit()
    return FileResponse(
        path, media_type="image/jpeg", headers={"Cache-Control": "private, no-store"}
    )
