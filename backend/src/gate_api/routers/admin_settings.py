"""Runtime settings (PRD A-10). Changes take effect at once, without a restart."""

from fastapi import APIRouter, Request

from gate_api import security
from gate_api.schemas.admin import SettingsOut, SettingsUpdate
from gate_api.security import DB, AdminUser
from gate_api.services import settings as settings_service

router = APIRouter(prefix="/settings", tags=["settings"])


@router.get("")
def get_settings(db: DB, _: AdminUser) -> SettingsOut:
    return SettingsOut.model_validate(settings_service.all_settings(db))


@router.patch("")
def update_settings(
    body: SettingsUpdate, request: Request, db: DB, admin: AdminUser
) -> SettingsOut:
    values = settings_service.update_settings(
        db,
        body.model_dump(exclude_none=True),
        actor_id=admin.id,
        ip=security.client_ip(request),
    )
    db.commit()
    return SettingsOut.model_validate(values)
