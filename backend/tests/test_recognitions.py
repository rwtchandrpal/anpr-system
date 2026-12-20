from fastapi.testclient import TestClient
from helpers import FakeReader, jpeg, plate_read
from sqlalchemy.orm import Session

from gate_api.models import Entry, RegisteredVehicle
from gate_api.services.recognition import Engine


def _upload(client: TestClient, data: bytes | None = None):
    return client.post(
        "/api/recognitions", files={"photo": ("car.jpg", data or jpeg(), "image/jpeg")}
    )


def _register(db: Session, plate="MH12AB1234", **kw):
    db.add(RegisteredVehicle(plate=plate, owner_name="Asha", category="staff", **kw))
    db.flush()


def test_registered_plate_is_allowed(guard_client: TestClient, db: Session):
    _register(db)
    response = _upload(guard_client)
    assert response.status_code == 201, response.text
    body = response.json()
    assert (body["decision"], body["decision_reason"], body["outcome"]) == (
        "allow",
        "REGISTERED",
        "auto_allowed",
    )
    assert body["plate"] == "MH12AB1234"
    assert body["vehicle"]["owner_name"] == "Asha"
    assert body["has_crop"] is True
    assert body["model_version"] == "det-test+ocr-test"
    entry = db.get(Entry, body["id"])
    assert entry.plate_raw == "MH12AB1234" and entry.source == "photo"
    assert guard_client.get(f"/api/entries/{body['id']}/crop").status_code == 200


def test_unregistered_plate_is_check_visitor(guard_client: TestClient):
    body = _upload(guard_client).json()
    assert (body["decision"], body["decision_reason"], body["entry_type"], body["outcome"]) == (
        "check",
        "NOT_REGISTERED",
        "visitor",
        "pending",
    )


def test_low_confidence_registered_is_check(guard_client: TestClient, db: Session, reader):
    _register(db)
    reader.result = plate_read(confidence=0.5)
    assert _upload(guard_client).json()["decision_reason"] == "LOW_CONFIDENCE"


def test_no_plate_found_is_unreadable(guard_client: TestClient, reader):
    reader.result = None
    body = _upload(guard_client).json()
    assert (body["decision"], body["decision_reason"], body["has_crop"]) == (
        "check",
        "UNREADABLE",
        False,
    )


def test_recognition_error_is_system_error_not_500(guard_client: TestClient, reader):
    reader.result = RuntimeError("onnx crashed")
    response = _upload(guard_client)
    assert response.status_code == 201
    assert (response.json()["decision"], response.json()["decision_reason"]) == (
        "check",
        "SYSTEM_ERROR",
    )


def test_models_not_loaded_gives_503(guard_client: TestClient):
    from gate_api.main import app

    app.state.engine = Engine(None, "missing")
    assert _upload(guard_client).status_code == 503


def test_rejects_non_image(guard_client: TestClient):
    assert _upload(guard_client, b"GIF89a....").status_code == 422
    assert _upload(guard_client, b"\xff\xd8\xff garbage").status_code == 422


def test_rejects_large_upload(guard_client: TestClient, monkeypatch):
    from gate_api.config import settings

    monkeypatch.setattr(settings, "max_upload_mb", 0)
    assert _upload(guard_client).status_code == 413


def test_needs_login(client: TestClient):
    assert _upload(client).status_code == 401


def test_fake_reader_default():
    assert FakeReader().read_plate(None) is None
