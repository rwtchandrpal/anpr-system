"""Runtime settings: the ``settings`` table overrides the ``.env`` defaults (PRD A-10)."""

from typing import Any

from sqlalchemy.orm import Session

from gate_api.config import settings as env_settings
from gate_api.models import SettingRow

DEFAULTS: dict[str, str] = {
    # key -> attribute of gate_api.config.Settings that gives the default
    "confidence_threshold": "confidence_threshold",
    "duplicate_window_seconds": "duplicate_window_seconds",
    "image_retention_days": "image_retention_days",
    "unresolved_after_minutes": "unresolved_after_minutes",
}


def get_setting(db: Session, key: str) -> Any:
    if key not in DEFAULTS:
        raise KeyError(key)
    row = db.get(SettingRow, key)
    return row.value if row is not None else getattr(env_settings, DEFAULTS[key])


def confidence_threshold(db: Session) -> float:
    return float(get_setting(db, "confidence_threshold"))


def all_settings(db: Session) -> dict[str, Any]:
    return {key: get_setting(db, key) for key in DEFAULTS}


def update_settings(
    db: Session, changes: dict[str, Any], *, actor_id: int, ip: str | None
) -> dict[str, Any]:
    """Write changed values to the settings table (takes effect at once) and audit them."""
    from gate_api.services import audit

    before = all_settings(db)
    changed = {k: v for k, v in changes.items() if v is not None and before.get(k) != v}
    for key, value in changed.items():
        if key not in DEFAULTS:
            raise KeyError(key)
        row = db.get(SettingRow, key)
        if row is None:
            db.add(SettingRow(key=key, value=value))
        else:
            row.value = value
    db.flush()
    if changed:
        audit.record(
            db,
            "settings.update",
            user_id=actor_id,
            entity="settings",
            before={k: before[k] for k in changed},
            after=changed,
            ip=ip,
        )
    return all_settings(db)
