from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from gate_api.schemas.common import Page


class VehicleSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    plate: str
    owner_name: str
    category: str
    department: str | None
    status: str
    block_reason: str | None


class EntryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    captured_at: datetime
    source: str
    camera_id: int | None
    plate: str | None
    plate_raw: str | None
    plate_normalized: str | None
    plate_auto_corrected: str | None
    plate_guard_corrected: str | None
    corrections: list[str] | None
    plate_format: str | None
    format_valid: bool | None
    confidence: float | None
    entry_type: str
    decision: Literal["allow", "check"]
    decision_reason: str
    outcome: str
    vehicle: VehicleSummary | None
    suggested_vehicle: VehicleSummary | None
    purpose_id: int | None
    purpose_note: str | None
    resolved_by: int | None
    resolved_at: datetime | None
    has_crop: bool
    model_version: str | None
    latency_ms: dict[str, Any] | None


class PlateCorrection(BaseModel):
    plate: str = Field(min_length=1, max_length=20)


class Resolution(BaseModel):
    outcome: Literal["allowed", "turned_away"]
    purpose_id: int | None = None
    purpose_note: str | None = Field(default=None, max_length=200)


class PurposeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    label: str
    sort_order: int


class EntryPage(Page[EntryOut]):
    match: str = "all"
    """How ``q`` matched: all (no query), exact, partial, fuzzy or none."""
