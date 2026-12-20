from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from gate_api.schemas.entries import EntryOut


class SettingsOut(BaseModel):
    confidence_threshold: float
    duplicate_window_seconds: int
    image_retention_days: int
    unresolved_after_minutes: int


class SettingsUpdate(BaseModel):
    """Only the fields given are changed. Limits keep the gate safe and the data useful."""

    model_config = ConfigDict(extra="forbid")

    confidence_threshold: float | None = Field(default=None, ge=0.5, le=0.99)
    duplicate_window_seconds: int | None = Field(default=None, ge=0, le=3600)
    image_retention_days: int | None = Field(default=None, ge=0, le=365)
    unresolved_after_minutes: int | None = Field(default=None, ge=1, le=1440)


class PurposeAdminOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    label: str
    is_active: bool
    sort_order: int


class PurposeCreate(BaseModel):
    label: str = Field(min_length=1, max_length=60)
    sort_order: int = Field(default=0, ge=0, le=1000)


class PurposeUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    label: str | None = Field(default=None, min_length=1, max_length=60)
    is_active: bool | None = None
    sort_order: int | None = Field(default=None, ge=0, le=1000)


class AuditOut(BaseModel):
    id: int
    at: datetime
    user_id: int | None
    username: str | None
    action: str
    entity: str | None
    entity_id: str | None
    before: dict[str, Any] | None
    after: dict[str, Any] | None
    ip: str | None


class EntryDetail(EntryOut):
    audit: list[AuditOut] | None = None
    """Admins only: every audit row about this entry, oldest first."""
