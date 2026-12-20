"""Bulk vehicle import from CSV or Excel with a dry-run preview (PRD A-2).

Every row is checked; rows with errors are reported and never imported. On commit only the
good rows are inserted.
"""

import csv
import io
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from gate_api.models import RegisteredVehicle
from gate_api.schemas.vehicles import VehicleIn
from gate_api.services import audit, vehicles

MAX_ROWS = 5000
COLUMNS = {
    "plate": "plate",
    "plate_number": "plate",
    "number": "plate",
    "owner_name": "owner_name",
    "owner": "owner_name",
    "name": "owner_name",
    "category": "category",
    "department": "department",
    "valid_until": "valid_until",
    "notes": "notes",
}
_DATE_FORMATS = ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y")


class ImportFileError(ValueError):
    """The file as a whole cannot be read. The message is safe to show."""


@dataclass
class Row:
    number: int
    data: dict[str, Any]
    errors: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors


def read_table(filename: str, content: bytes) -> list[dict[str, Any]]:
    """Rows as dicts keyed by our column names. Unknown columns are ignored."""
    name = filename.lower()
    if name.endswith(".csv"):
        raw = _read_csv(content)
    elif name.endswith(".xlsx"):
        raw = _read_xlsx(content)
    else:
        raise ImportFileError("Upload a .csv or .xlsx file")
    if not raw:
        raise ImportFileError("The file is empty")
    header = [_column(h) for h in raw[0]]
    if "plate" not in header or "owner_name" not in header:
        raise ImportFileError("The file needs at least 'plate' and 'owner_name' columns")
    rows = []
    for values in raw[1:]:
        if all(v in (None, "") for v in values):
            continue
        rows.append({h: v for h, v in zip(header, values, strict=False) if h})
    if len(rows) > MAX_ROWS:
        raise ImportFileError(f"Too many rows (max {MAX_ROWS})")
    return rows


def _column(header: Any) -> str | None:
    key = str(header or "").strip().lower().replace(" ", "_")
    return COLUMNS.get(key)


def _read_csv(content: bytes) -> list[list[Any]]:
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ImportFileError("CSV must be UTF-8 encoded") from exc
    return [row for row in csv.reader(io.StringIO(text))]


def _read_xlsx(content: bytes) -> list[list[Any]]:
    from openpyxl import load_workbook

    try:
        book = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
    except Exception as exc:  # openpyxl raises many types for a bad file
        raise ImportFileError("Could not read the Excel file") from exc
    sheet = book.worksheets[0]
    return [list(r) for r in sheet.iter_rows(values_only=True)]


def _parse_date(value: Any) -> date | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(str(value).strip(), fmt).date()
        except ValueError:
            continue
    raise ValueError(f"valid_until '{value}' is not a date (use YYYY-MM-DD or DD-MM-YYYY)")


def check_rows(db: Session, raw_rows: list[dict[str, Any]]) -> list[Row]:
    rows: list[Row] = []
    seen: dict[str, int] = {}
    for i, raw in enumerate(raw_rows, start=2):
        data = {
            k: (str(v).strip() if v is not None and k != "valid_until" else v)
            for k, v in raw.items()
        }
        data = {k: (None if v == "" else v) for k, v in data.items()}
        data["category"] = (data.get("category") or "other").lower()
        row = Row(i, data)
        try:
            data["valid_until"] = _parse_date(data.get("valid_until"))
        except ValueError as exc:
            row.errors.append(str(exc))
        try:
            data["plate"] = vehicles.clean_plate(data.get("plate") or "")
        except vehicles.VehicleError as exc:
            row.errors.append(str(exc))
        else:
            if data["plate"] in seen:
                row.errors.append(f"Duplicate of row {seen[data['plate']]} in this file")
            else:
                seen[data["plate"]] = i
        try:
            VehicleIn.model_validate(data)
        except ValidationError as exc:
            for err in exc.errors():
                if err["loc"] and err["loc"][0] != "plate":
                    row.errors.append(f"{err['loc'][0]}: {err['msg']}")
        rows.append(row)

    plates = [r.data["plate"] for r in rows if isinstance(r.data.get("plate"), str)]
    existing = set(
        db.scalars(select(RegisteredVehicle.plate).where(RegisteredVehicle.plate.in_(plates)))
    )
    for row in rows:
        if row.data.get("plate") in existing:
            row.errors.append(f"{row.data['plate']} is already registered")
    return rows


def import_rows(
    db: Session, rows: list[Row], *, actor_id: int, filename: str, ip: str | None
) -> int:
    """Insert the good rows. Returns how many were imported."""
    good = [r for r in rows if r.ok]
    for row in good:
        fields = VehicleIn.model_validate(row.data).model_dump()
        db.add(RegisteredVehicle(**fields, created_by=actor_id))
    db.flush()
    audit.record(
        db,
        "vehicle.import",
        user_id=actor_id,
        entity="vehicle",
        ip=ip,
        after={
            "file": filename[:200],
            "imported": len(good),
            "skipped": len(rows) - len(good),
            "plates": [r.data["plate"] for r in good],
        },
    )
    return len(good)
