from typing import Annotated

from fastapi import APIRouter, File, HTTPException, Query, Request, UploadFile, status

from gate_api import security
from gate_api.models import RegisteredVehicle
from gate_api.routers.errors import field_error, read_upload
from gate_api.schemas.common import Page
from gate_api.schemas.vehicles import (
    ImportResult,
    ImportRowOut,
    VehicleIn,
    VehicleOut,
    VehicleStatus,
    VehicleUpdate,
)
from gate_api.security import DB, AdminUser
from gate_api.services import imports
from gate_api.services import vehicles as vehicle_service

router = APIRouter(prefix="/vehicles", tags=["vehicles"])


def _error(exc: vehicle_service.VehicleError) -> HTTPException:
    return field_error(exc.field, str(exc), 409 if exc.conflict else 422)


@router.get("")
def list_vehicles(
    db: DB,
    _: AdminUser,
    q: Annotated[str | None, Query(max_length=50)] = None,
    status_: Annotated[VehicleStatus | None, Query(alias="status")] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Page[VehicleOut]:
    items, total = vehicle_service.list_vehicles(
        db, q=q, status=status_, limit=limit, offset=offset
    )
    return Page(items=[VehicleOut.model_validate(v) for v in items], total=total)


@router.post("", status_code=status.HTTP_201_CREATED)
def create_vehicle(body: VehicleIn, request: Request, db: DB, admin: AdminUser) -> VehicleOut:
    try:
        vehicle = vehicle_service.create_vehicle(
            db, body.model_dump(), actor_id=admin.id, ip=security.client_ip(request)
        )
    except vehicle_service.VehicleError as exc:
        raise _error(exc) from exc
    db.commit()
    return VehicleOut.model_validate(vehicle)


@router.post("/import")
async def import_vehicles(
    request: Request,
    db: DB,
    admin: AdminUser,
    file: Annotated[UploadFile, File()],
    dry_run: bool = True,
) -> ImportResult:
    content = await read_upload(file)
    filename = file.filename or "upload"
    try:
        raw_rows = imports.read_table(filename, content)
    except imports.ImportFileError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(exc)) from exc
    rows = imports.check_rows(db, raw_rows)
    imported = 0
    if not dry_run:
        imported = imports.import_rows(
            db, rows, actor_id=admin.id, filename=filename, ip=security.client_ip(request)
        )
        db.commit()
    ok_rows = sum(r.ok for r in rows)
    return ImportResult(
        dry_run=dry_run,
        total_rows=len(rows),
        ok_rows=ok_rows,
        error_rows=len(rows) - ok_rows,
        imported=imported,
        rows=[
            ImportRowOut(
                row=r.number,
                plate=r.data.get("plate") if isinstance(r.data.get("plate"), str) else None,
                owner_name=r.data.get("owner_name"),
                ok=r.ok,
                errors=r.errors,
            )
            for r in rows
        ],
    )


def _get(db: DB, vehicle_id: int) -> RegisteredVehicle:
    vehicle = db.get(RegisteredVehicle, vehicle_id)
    if vehicle is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Vehicle not found")
    return vehicle


@router.get("/{vehicle_id}")
def get_vehicle(vehicle_id: int, db: DB, _: AdminUser) -> VehicleOut:
    return VehicleOut.model_validate(_get(db, vehicle_id))


@router.patch("/{vehicle_id}")
def update_vehicle(
    vehicle_id: int, body: VehicleUpdate, request: Request, db: DB, admin: AdminUser
) -> VehicleOut:
    vehicle = _get(db, vehicle_id)
    changes = body.model_dump(exclude_unset=True)
    for required in ("plate", "owner_name", "category", "status"):
        if required in changes and changes[required] is None:
            raise field_error(required, "This field cannot be empty")
    try:
        vehicle_service.update_vehicle(
            db, vehicle, changes, actor_id=admin.id, ip=security.client_ip(request)
        )
    except vehicle_service.VehicleError as exc:
        db.rollback()
        raise _error(exc) from exc
    db.commit()
    return VehicleOut.model_validate(vehicle)
