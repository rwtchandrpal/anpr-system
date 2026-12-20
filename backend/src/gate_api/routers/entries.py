from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Query, Request, status
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from gate_api import security
from gate_api.models import Entry, RegisteredVehicle, User
from gate_api.routers.errors import field_error
from gate_api.schemas.entries import (
    EntryOut,
    EntryPage,
    PlateCorrection,
    Resolution,
    VehicleSummary,
)
from gate_api.schemas.worker import ManualEntry
from gate_api.security import DB, CurrentUser
from gate_api.services import audit, images, search
from gate_api.services import entries as entry_service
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


@router.get("")
def list_entries(
    request: Request,
    db: DB,
    user: CurrentUser,
    q: Annotated[str | None, Query(max_length=40)] = None,
    date_from: Annotated[date | None, Query(alias="from")] = None,
    date_to: Annotated[date | None, Query(alias="to")] = None,
    entry_type: Literal["registered", "visitor", "unknown"] | None = None,
    decision: Literal["allow", "check"] | None = None,
    outcome: str | None = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> EntryPage:
    """Latest first. Guards always get today only; admins may filter by date range.
    ``q`` searches plates: exact, then partial (3+ characters), then fuzzy (PRD A-4)."""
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


@router.get("/{entry_id}")
def get_entry(entry_id: int, db: DB, user: CurrentUser) -> EntryOut:
    return entry_out(db, get_visible_entry(db, entry_id, user))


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
