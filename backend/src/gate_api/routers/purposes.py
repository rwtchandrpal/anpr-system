"""Visit purposes: guards get the active pick-list; admins edit it (ADM-12)."""

from fastapi import APIRouter, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from gate_api import security
from gate_api.models import VisitPurpose
from gate_api.schemas.admin import PurposeAdminOut, PurposeCreate, PurposeUpdate
from gate_api.schemas.entries import PurposeOut
from gate_api.security import DB, AdminUser, CurrentUser
from gate_api.services import audit
from gate_api.services.entries import active_purposes

router = APIRouter(prefix="/purposes", tags=["purposes"])


def _snapshot(p: VisitPurpose) -> dict:
    return {"label": p.label, "is_active": p.is_active, "sort_order": p.sort_order}


@router.get("")
def list_purposes(db: DB, _: CurrentUser) -> list[PurposeOut]:
    return [PurposeOut.model_validate(p) for p in active_purposes(db)]


@router.get("/all")
def list_all_purposes(db: DB, _: AdminUser) -> list[PurposeAdminOut]:
    rows = db.scalars(select(VisitPurpose).order_by(VisitPurpose.sort_order, VisitPurpose.id))
    return [PurposeAdminOut.model_validate(p) for p in rows]


def _save(db, purpose: VisitPurpose) -> None:
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "A purpose with this name exists") from exc


@router.post("", status_code=status.HTTP_201_CREATED)
def create_purpose(
    body: PurposeCreate, request: Request, db: DB, admin: AdminUser
) -> PurposeAdminOut:
    purpose = VisitPurpose(label=body.label.strip(), sort_order=body.sort_order, is_active=True)
    db.add(purpose)
    _save(db, purpose)
    audit.record(
        db,
        "purpose.create",
        user_id=admin.id,
        entity="purpose",
        entity_id=purpose.id,
        after=_snapshot(purpose),
        ip=security.client_ip(request),
    )
    db.commit()
    return PurposeAdminOut.model_validate(purpose)


@router.patch("/{purpose_id}")
def update_purpose(
    purpose_id: int, body: PurposeUpdate, request: Request, db: DB, admin: AdminUser
) -> PurposeAdminOut:
    """Rename, hide (``is_active: false``) or reorder. Purposes are never deleted, so old
    entries keep their purpose."""
    purpose = db.get(VisitPurpose, purpose_id)
    if purpose is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Purpose not found")
    before = _snapshot(purpose)
    for key, value in body.model_dump(exclude_none=True).items():
        setattr(purpose, key, value.strip() if isinstance(value, str) else value)
    _save(db, purpose)
    audit.record(
        db,
        "purpose.update",
        user_id=admin.id,
        entity="purpose",
        entity_id=purpose.id,
        before=before,
        after=_snapshot(purpose),
        ip=security.client_ip(request),
    )
    db.commit()
    return PurposeAdminOut.model_validate(purpose)
