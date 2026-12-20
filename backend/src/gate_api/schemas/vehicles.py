from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Category = Literal["staff", "student", "other"]
VehicleStatus = Literal["active", "inactive", "blocked"]


class VehicleIn(BaseModel):
    plate: str = Field(min_length=1, max_length=20, description="Normalised by the server")
    owner_name: str = Field(min_length=1, max_length=100)
    category: Category
    department: str | None = Field(default=None, max_length=100)
    valid_until: date | None = None
    status: VehicleStatus = "active"
    block_reason: str | None = Field(default=None, max_length=300)
    notes: str | None = Field(default=None, max_length=500)


class VehicleUpdate(BaseModel):
    """Only the fields that are sent are changed."""

    plate: str | None = Field(default=None, min_length=1, max_length=20)
    owner_name: str | None = Field(default=None, min_length=1, max_length=100)
    category: Category | None = None
    department: str | None = Field(default=None, max_length=100)
    valid_until: date | None = None
    status: VehicleStatus | None = None
    block_reason: str | None = Field(default=None, max_length=300)
    notes: str | None = Field(default=None, max_length=500)


class VehicleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    plate: str
    owner_name: str
    category: Category
    department: str | None
    valid_until: date | None
    status: VehicleStatus
    block_reason: str | None
    notes: str | None
    created_at: datetime
    updated_at: datetime


class ImportRowOut(BaseModel):
    row: int
    """Row number in the file (the header is row 1)."""
    plate: str | None
    owner_name: str | None
    ok: bool
    errors: list[str]


class ImportResult(BaseModel):
    dry_run: bool
    total_rows: int
    ok_rows: int
    error_rows: int
    imported: int
    rows: list[ImportRowOut]
