"""Registered vehicles: create, edit, deactivate, block, search (PRD A-1, A-3)."""

from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from anpr_core.grammar import is_valid, normalize
from gate_api.models import RegisteredVehicle
from gate_api.services import audit

_FIELDS = (
    "plate",
    "owner_name",
    "category",
    "department",
    "valid_until",
    "status",
    "block_reason",
    "notes",
)


class VehicleError(ValueError):
    """A rule broken by a vehicle change. ``field`` names the input at fault."""

    def __init__(self, field: str, message: str, *, conflict: bool = False) -> None:
        super().__init__(message)
        self.field = field
        self.conflict = conflict


def clean_plate(raw: str) -> str:
    """Normalise like OCR output, then require a valid Indian plate format."""
    plate = normalize(raw)
    if not is_valid(plate):
        raise VehicleError("plate", f"'{raw}' is not a valid Indian plate number")
    return plate


def snapshot(vehicle: RegisteredVehicle) -> dict[str, Any]:
    data = {f: getattr(vehicle, f) for f in _FIELDS}
    if data["valid_until"] is not None:
        data["valid_until"] = data["valid_until"].isoformat()
    return data


def _check_unique(db: Session, plate: str, exclude_id: int | None = None) -> None:
    query = select(RegisteredVehicle.id).where(RegisteredVehicle.plate == plate)
    if exclude_id is not None:
        query = query.where(RegisteredVehicle.id != exclude_id)
    if db.scalar(query) is not None:
        raise VehicleError("plate", f"{plate} is already registered", conflict=True)


def _check_block_reason(vehicle: RegisteredVehicle) -> None:
    if vehicle.status == "blocked" and not (vehicle.block_reason or "").strip():
        raise VehicleError("block_reason", "Give a reason when blocking a vehicle")
    if vehicle.status != "blocked":
        vehicle.block_reason = None


def create_vehicle(
    db: Session, data: dict[str, Any], *, actor_id: int | None, ip: str | None = None
) -> RegisteredVehicle:
    data = dict(data)
    data["plate"] = clean_plate(data["plate"])
    _check_unique(db, data["plate"])
    vehicle = RegisteredVehicle(**data, created_by=actor_id)
    _check_block_reason(vehicle)
    db.add(vehicle)
    db.flush()
    audit.record(
        db,
        "vehicle.create",
        user_id=actor_id,
        entity="vehicle",
        entity_id=vehicle.id,
        after=snapshot(vehicle),
        ip=ip,
    )
    return vehicle


def update_vehicle(
    db: Session,
    vehicle: RegisteredVehicle,
    changes: dict[str, Any],
    *,
    actor_id: int,
    ip: str | None = None,
) -> RegisteredVehicle:
    before = snapshot(vehicle)
    if "plate" in changes:
        changes["plate"] = clean_plate(changes["plate"])
        _check_unique(db, changes["plate"], exclude_id=vehicle.id)
    for field, value in changes.items():
        setattr(vehicle, field, value)
    _check_block_reason(vehicle)
    db.flush()
    audit.record(
        db,
        "vehicle.update",
        user_id=actor_id,
        entity="vehicle",
        entity_id=vehicle.id,
        before=before,
        after=snapshot(vehicle),
        ip=ip,
    )
    return vehicle


def list_vehicles(
    db: Session, *, q: str | None, status: str | None, limit: int, offset: int
) -> tuple[list[RegisteredVehicle], int]:
    """Search by plate (normalised, substring) or owner name; newest first."""
    query = select(RegisteredVehicle)
    if q and q.strip():
        conditions = [RegisteredVehicle.owner_name.ilike(f"%{_escape(q.strip())}%")]
        plate_q = normalize(q)
        if plate_q:
            conditions.append(RegisteredVehicle.plate.contains(plate_q, autoescape=True))
        query = query.where(or_(*conditions))
    if status:
        query = query.where(RegisteredVehicle.status == status)
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    items = db.scalars(
        query.order_by(RegisteredVehicle.id.desc()).limit(limit).offset(offset)
    ).all()
    return list(items), total


def _escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
