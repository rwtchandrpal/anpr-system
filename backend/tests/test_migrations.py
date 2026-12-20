from datetime import UTC, datetime

import pytest
from alembic.autogenerate import compare_metadata
from alembic.runtime.migration import MigrationContext
from sqlalchemy import Engine, inspect, select, text
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.orm import Session

from gate_api.models import AuditLog, Base, Entry, RegisteredVehicle, VisitPurpose


def test_all_tables_created(db_engine: Engine):
    tables = set(inspect(db_engine).get_table_names())
    assert {
        "users",
        "sessions",
        "registered_vehicles",
        "entries",
        "visit_purposes",
        "audit_log",
        "settings",
    } <= tables


def test_models_match_migrations(db_engine: Engine):
    with db_engine.connect() as conn:
        diff = compare_metadata(MigrationContext.configure(conn), Base.metadata)
    assert diff == []


def test_default_purposes_seeded(db: Session):
    labels = db.scalars(select(VisitPurpose.label).order_by(VisitPurpose.sort_order)).all()
    assert labels == ["Admission office", "Department visit", "Delivery", "Event", "Other"]


def test_plate_column_prefers_guard_then_auto_then_normalized(db: Session):
    entry = Entry(
        captured_at=datetime.now(UTC),
        source="photo",
        plate_normalized="MH12AB1Z34",
        entry_type="unknown",
        decision="check",
        decision_reason="INVALID_FORMAT",
        outcome="pending",
    )
    db.add(entry)
    db.flush()
    db.refresh(entry)
    assert entry.plate == "MH12AB1Z34"

    entry.plate_auto_corrected = "MH12AB1234"
    db.flush()
    db.refresh(entry)
    assert entry.plate == "MH12AB1234"

    entry.plate_guard_corrected = "MH12AB1235"
    db.flush()
    db.refresh(entry)
    assert entry.plate == "MH12AB1235"
    assert entry.plate_normalized == "MH12AB1Z34"  # raw reads are kept


def test_vehicle_plate_check_constraint(db: Session):
    db.add(RegisteredVehicle(plate="mh 12", owner_name="X", category="staff"))
    with pytest.raises(IntegrityError):
        db.flush()


def test_audit_log_is_append_only(db: Session):
    row = AuditLog(action="test")
    db.add(row)
    db.flush()
    with pytest.raises(DBAPIError, match="append-only"):
        db.execute(text("UPDATE audit_log SET action = 'changed' WHERE id = :id"), {"id": row.id})
