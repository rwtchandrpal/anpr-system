from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from helpers import actions, jpeg, plate_read
from sqlalchemy.orm import Session

from gate_api.models import AuditLog, Entry, RegisteredVehicle, VisitPurpose


def _recognise(client: TestClient) -> dict:
    response = client.post("/api/recognitions", files={"photo": ("car.jpg", jpeg(), "image/jpeg")})
    assert response.status_code == 201, response.text
    return response.json()


def _register(db: Session, plate="MH12AB1234", status="active"):
    vehicle = RegisteredVehicle(plate=plate, owner_name="Asha", category="staff", status=status)
    db.add(vehicle)
    db.flush()
    return vehicle


def _purpose(db: Session, label="Delivery") -> int:
    return db.query(VisitPurpose).filter_by(label=label).one().id


def test_correcting_to_registered_plate_turns_check_into_allow(
    guard_client: TestClient, db: Session, reader
):
    _register(db)
    reader.result = plate_read("MH12AB1Z34")  # misread
    entry = _recognise(guard_client)
    assert entry["decision"] == "check"

    response = guard_client.patch(
        f"/api/entries/{entry['id']}/plate", json={"plate": "mh12 ab1234"}
    )
    assert response.status_code == 200
    body = response.json()
    assert (body["decision"], body["decision_reason"], body["outcome"]) == (
        "allow",
        "REGISTERED",
        "auto_allowed",
    )
    assert body["plate"] == "MH12AB1234"
    assert body["plate_guard_corrected"] == "MH12AB1234"
    assert body["plate_raw"] == "MH12AB1Z34"  # raw read kept
    row = db.query(AuditLog).filter_by(action="entry.correct_plate").one()
    assert row.before["decision"] == "check" and row.after["decision"] == "allow"


def test_correcting_to_unregistered_plate_stays_check(guard_client: TestClient, reader):
    reader.result = plate_read("MH12AB1Z34")
    entry = _recognise(guard_client)
    body = guard_client.patch(
        f"/api/entries/{entry['id']}/plate", json={"plate": "KA01MJ2022"}
    ).json()
    assert (body["decision"], body["decision_reason"]) == ("check", "NOT_REGISTERED")


def test_correcting_to_blocked_vehicle_stays_check(guard_client: TestClient, db: Session, reader):
    _register(db, status="blocked")
    reader.result = None
    entry = _recognise(guard_client)
    body = guard_client.patch(
        f"/api/entries/{entry['id']}/plate", json={"plate": "MH12AB1234"}
    ).json()
    assert body["decision_reason"] == "BLOCKED"


def test_empty_correction_rejected(guard_client: TestClient):
    entry = _recognise(guard_client)
    response = guard_client.patch(f"/api/entries/{entry['id']}/plate", json={"plate": " - "})
    assert response.status_code == 422


def test_resolve_visitor_stores_purpose_and_outcome(guard_client: TestClient, db: Session):
    entry = _recognise(guard_client)
    response = guard_client.post(
        f"/api/entries/{entry['id']}/resolve",
        json={"outcome": "allowed", "purpose_id": _purpose(db), "purpose_note": "Courier"},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["outcome"] == "allowed"
    assert body["purpose_id"] == _purpose(db) and body["purpose_note"] == "Courier"
    assert body["resolved_at"] is not None and body["resolved_by"] is not None
    assert actions(db, "entry.") == ["entry.resolve"]


def test_visitor_allowed_needs_purpose(guard_client: TestClient):
    entry = _recognise(guard_client)
    response = guard_client.post(f"/api/entries/{entry['id']}/resolve", json={"outcome": "allowed"})
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "purpose_id"]


def test_turned_away_needs_no_purpose(guard_client: TestClient):
    entry = _recognise(guard_client)
    response = guard_client.post(
        f"/api/entries/{entry['id']}/resolve", json={"outcome": "turned_away"}
    )
    assert response.json()["outcome"] == "turned_away"


def test_cannot_resolve_allow_entry(guard_client: TestClient, db: Session):
    _register(db)
    entry = _recognise(guard_client)
    response = guard_client.post(
        f"/api/entries/{entry['id']}/resolve", json={"outcome": "turned_away"}
    )
    assert response.status_code == 409


def test_inactive_purpose_rejected(guard_client: TestClient, db: Session):
    purpose = db.get(VisitPurpose, _purpose(db, "Event"))
    purpose.is_active = False
    db.flush()
    entry = _recognise(guard_client)
    response = guard_client.post(
        f"/api/entries/{entry['id']}/resolve",
        json={"outcome": "allowed", "purpose_id": purpose.id},
    )
    assert response.status_code == 422


def test_purposes_list_active_in_order(guard_client: TestClient, db: Session):
    db.get(VisitPurpose, _purpose(db, "Event")).is_active = False
    db.flush()
    labels = [p["label"] for p in guard_client.get("/api/purposes").json()]
    assert labels == ["Admission office", "Department visit", "Delivery", "Other"]


def _old_entry(db: Session, days_ago: int) -> Entry:
    entry = Entry(
        captured_at=datetime.now(UTC) - timedelta(days=days_ago),
        source="photo",
        entry_type="unknown",
        decision="check",
        decision_reason="UNREADABLE",
        outcome="pending",
    )
    db.add(entry)
    db.flush()
    return entry


def test_guard_lists_only_today(guard_client: TestClient, db: Session):
    old = _old_entry(db, 3)
    today = _recognise(guard_client)
    body = guard_client.get("/api/entries?from=2000-01-01").json()
    assert [e["id"] for e in body["items"]] == [today["id"]]
    assert guard_client.get(f"/api/entries/{old.id}").status_code == 404
    assert (
        guard_client.patch(f"/api/entries/{old.id}/plate", json={"plate": "MH12AB1234"}).status_code
        == 404
    )


def test_admin_lists_all_days_latest_first(admin_client: TestClient, db: Session):
    old = _old_entry(db, 3)
    today = _recognise(admin_client)
    ids = [e["id"] for e in admin_client.get("/api/entries").json()["items"]]
    assert ids == [today["id"], old.id]
    checks = admin_client.get("/api/entries?decision=check").json()
    assert checks["total"] == 2
    assert admin_client.get(f"/api/entries/{old.id}").status_code == 200
