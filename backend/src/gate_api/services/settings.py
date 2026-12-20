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
