from fastapi.testclient import TestClient
from helpers import actions
from sqlalchemy.orm import Session

from gate_api.models import AuditLog

CAR = {"plate": "mh 12 ab 1234", "owner_name": "Asha Rao", "category": "staff"}


def test_create_normalises_plate(admin_client: TestClient):
    response = admin_client.post("/api/vehicles", json=CAR)
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["plate"] == "MH12AB1234"
    assert body["status"] == "active"


def test_duplicate_plate_rejected(admin_client: TestClient):
    admin_client.post("/api/vehicles", json=CAR)
    response = admin_client.post("/api/vehicles", json=CAR | {"plate": "MH-12-AB-1234"})
    assert response.status_code == 409
    assert response.json()["detail"][0]["loc"] == ["body", "plate"]


def test_invalid_plate_rejected(admin_client: TestClient):
    for plate in ("XX12AB1234", "hello", "MH12AB12345"):
        response = admin_client.post("/api/vehicles", json=CAR | {"plate": plate})
        assert response.status_code == 422, plate
        assert response.json()["detail"][0]["loc"] == ["body", "plate"]


def test_bh_plate_accepted(admin_client: TestClient):
    response = admin_client.post("/api/vehicles", json=CAR | {"plate": "22 BH 1234 AA"})
    assert response.status_code == 201
    assert response.json()["plate"] == "22BH1234AA"


def test_list_and_search(admin_client: TestClient):
    admin_client.post("/api/vehicles", json=CAR)
    admin_client.post(
        "/api/vehicles",
        json={"plate": "KA01MJ2022", "owner_name": "Vikram", "category": "student"},
    )
    all_ = admin_client.get("/api/vehicles").json()
    assert all_["total"] == 2
    assert [v["plate"] for v in admin_client.get("/api/vehicles?q=ab12").json()["items"]] == [
        "MH12AB1234"
    ]
    assert admin_client.get("/api/vehicles?q=vik").json()["items"][0]["plate"] == "KA01MJ2022"
    assert admin_client.get("/api/vehicles?q=100%25").json()["total"] == 0


def test_edit_deactivate_and_block(admin_client: TestClient, db: Session):
    vid = admin_client.post("/api/vehicles", json=CAR).json()["id"]
    response = admin_client.patch(f"/api/vehicles/{vid}", json={"status": "inactive"})
    assert response.json()["status"] == "inactive"
    assert admin_client.get("/api/vehicles?status=inactive").json()["total"] == 1

    no_reason = admin_client.patch(f"/api/vehicles/{vid}", json={"status": "blocked"})
    assert no_reason.status_code == 422
    blocked = admin_client.patch(
        f"/api/vehicles/{vid}", json={"status": "blocked", "block_reason": "Unpaid fine"}
    )
    assert blocked.json()["block_reason"] == "Unpaid fine"
    active = admin_client.patch(f"/api/vehicles/{vid}", json={"status": "active"})
    assert active.json()["block_reason"] is None

    assert actions(db, "vehicle.") == ["vehicle.create"] + ["vehicle.update"] * 3
    row = db.query(AuditLog).filter_by(action="vehicle.update").first()
    assert row.before["status"] == "active" and row.after["status"] == "inactive"


def test_edit_plate_to_existing_rejected(admin_client: TestClient):
    admin_client.post("/api/vehicles", json=CAR)
    vid = admin_client.post("/api/vehicles", json=CAR | {"plate": "KA01MJ2022"}).json()["id"]
    response = admin_client.patch(f"/api/vehicles/{vid}", json={"plate": "MH12AB1234"})
    assert response.status_code == 409


def test_guard_cannot_manage_vehicles(guard_client: TestClient):
    assert guard_client.get("/api/vehicles").status_code == 403
    assert guard_client.post("/api/vehicles", json=CAR).status_code == 403
