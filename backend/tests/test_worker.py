import json
from datetime import UTC, datetime, timedelta

import pytest
from helpers import actions, jpeg
from sqlalchemy import select

from gate_api.config import settings
from gate_api.models import Camera, Entry, RegisteredVehicle
from gate_api.services.events import bus

T0 = datetime(2026, 12, 20, 6, 0, tzinfo=UTC)


def read(track="cam1-trk-1", plate="MH12AB1234", **extra) -> dict:
    data = {
        "camera_id": 1,
        "track_key": track,
        "captured_at": T0.isoformat(),
        "raw_text": plate,
        "normalized": plate,
        "plate_format": "standard",
        "format_valid": True,
        "confidence": 0.95,
        "char_confidences": [0.95] * len(plate),
        "frames_used": 5,
        "model_version": "det-x+ocr-y",
    }
    return data | extra


def post(client, data: dict, crop: bytes | None = None):
    files = {"crop": ("crop.jpg", crop, "image/jpeg")} if crop else None
    return client.post("/api/worker/entries", data={"read": json.dumps(data)}, files=files)


@pytest.fixture
def registered(db):
    vehicle = RegisteredVehicle(plate="MH12AB1234", owner_name="A. Kumar", category="staff")
    db.add(vehicle)
    db.flush()
    return vehicle


@pytest.fixture(autouse=True)
def fixed_today(monkeypatch):
    import gate_api.routers.worker as worker_router

    monkeypatch.setattr(worker_router, "local_today", lambda: T0.date())


class TestAuth:
    @pytest.mark.parametrize(
        "header", [None, "Bearer wrong-token-0123456789abcdef", "Basic x", "Bearer "]
    )
    def test_bad_token_is_rejected(self, client, header):
        if header:
            client.headers["Authorization"] = header
        assert post(client, read()).status_code == 401
        assert client.post("/api/worker/heartbeat", json={"camera_id": 1}).status_code == 401

    def test_unset_or_short_token_rejects_everything(self, worker_client, monkeypatch):
        monkeypatch.setattr(settings, "worker_token", "")
        assert post(worker_client, read()).status_code == 401
        monkeypatch.setattr(settings, "worker_token", "short")
        worker_client.headers["Authorization"] = "Bearer short"
        assert post(worker_client, read()).status_code == 401

    def test_user_session_cannot_use_worker_routes(self, admin_client):
        assert post(admin_client, read()).status_code == 401


def test_registered_vehicle_is_allowed_with_crop(worker_client, db, registered):
    res = post(worker_client, read(), crop=jpeg())
    assert res.status_code == 201
    body = res.json()
    assert body["created"] is True
    entry = body["entry"]
    assert (entry["decision"], entry["source"], entry["camera_id"]) == ("allow", "live", 1)
    assert entry["has_crop"] is True
    saved = db.get(Entry, entry["id"])
    assert saved.model_version == "det-x+ocr-y" and saved.frames_used == 5
    assert db.get(Camera, 1) is not None  # created on first post


def test_api_rechecks_format_and_does_not_trust_worker(worker_client, db, registered):
    db.add(RegisteredVehicle(plate="NOTAPLATE", owner_name="X", category="staff"))
    db.flush()
    res = post(worker_client, read(plate="NOTAPLATE", format_valid=True))
    assert res.json()["entry"]["decision"] == "check"
    assert res.json()["entry"]["decision_reason"] == "INVALID_FORMAT"


def test_low_confidence_is_check(worker_client, registered):
    res = post(worker_client, read(confidence=0.5))
    assert res.json()["entry"]["decision_reason"] == "LOW_CONFIDENCE"


def test_empty_read_is_check(worker_client):
    res = post(
        worker_client,
        read(
            plate="",
            raw_text="",
            normalized="",
            format_valid=False,
            confidence=0.0,
            char_confidences=[],
        ),
    )
    assert res.status_code == 201
    assert res.json()["entry"]["decision"] == "check"


def test_same_track_is_idempotent(worker_client, db, registered):
    first = post(worker_client, read())
    again = post(worker_client, read())
    assert again.status_code == 200
    assert again.json() == {"created": False, "entry": first.json()["entry"]}
    assert len(db.scalars(select(Entry)).all()) == 1


def test_same_plate_within_window_is_duplicate(worker_client, db, registered):
    post(worker_client, read(track="trk-1"))
    later = T0 + timedelta(seconds=settings.duplicate_window_seconds - 1)
    res = post(worker_client, read(track="trk-2", captured_at=later.isoformat()))
    assert res.status_code == 200, res.text
    assert res.json()["created"] is False


def test_same_plate_after_window_is_new_entry(worker_client, registered):
    post(worker_client, read(track="trk-1"))
    later = T0 + timedelta(seconds=settings.duplicate_window_seconds + 1)
    assert post(worker_client, read(track="trk-2", captured_at=later.isoformat())).json()["created"]


def test_near_miss_plate_is_not_merged(worker_client, registered):
    post(worker_client, read(track="trk-1"))
    assert post(worker_client, read(track="trk-2", plate="MH12AB1235")).json()["created"]


def test_invalid_payloads(worker_client):
    assert worker_client.post("/api/worker/entries", data={"read": "{bad"}).status_code == 422
    assert post(worker_client, read(confidence=2)).status_code == 422
    assert post(worker_client, read(), crop=b"not a jpeg").status_code == 422


def test_heartbeat_creates_and_updates_camera(worker_client, admin_client, db):
    body = {"camera_id": 2, "name": "Main gate", "fps": 12.5, "queue_size": 0}
    assert worker_client.post("/api/worker/heartbeat", json=body).status_code == 204
    camera = db.get(Camera, 2)
    assert (camera.name, camera.fps) == ("Main gate", 12.5)
    cams = admin_client.get("/api/cameras").json()
    assert cams[0]["camera_id"] == 2 and cams[0]["online"] is True


def test_camera_goes_offline_without_heartbeat(db):
    from gate_api.services import cameras

    camera, came_online = cameras.heartbeat(
        db, camera_id=3, name="Side gate", fps=None, queue_size=None, worker_run_id=None, now=T0
    )
    assert came_online
    late = T0 + timedelta(seconds=settings.camera_offline_seconds + 1)
    assert cameras.status(camera, late)["online"] is False
    _, back = cameras.heartbeat(
        db, camera_id=3, name=None, fps=None, queue_size=None, worker_run_id=None, now=late
    )
    assert back


def test_new_entry_is_published(worker_client, registered, monkeypatch):
    sent = []
    monkeypatch.setattr(bus, "publish", lambda event, data: sent.append((event, data)))
    post(worker_client, read())
    post(worker_client, read())  # duplicate: not published again
    assert [e for e, _ in sent] == ["entry.created"]
    assert sent[0][1]["plate"] == "MH12AB1234"


def test_unresolved_job(db, guard_client, monkeypatch):
    from gate_api.services import entries as entry_service

    old = Entry(
        captured_at=T0,
        source="live",
        decision="check",
        decision_reason="NOT_REGISTERED",
        entry_type="visitor",
        outcome="pending",
        frames_used=1,
    )
    recent = Entry(
        captured_at=T0 + timedelta(minutes=9),
        source="live",
        decision="check",
        decision_reason="NOT_REGISTERED",
        entry_type="visitor",
        outcome="pending",
        frames_used=1,
    )
    db.add_all([old, recent])
    db.flush()
    changed = entry_service.mark_unresolved(db, now=T0 + timedelta(minutes=11), after_minutes=10)
    assert changed == [old]
    assert (old.outcome, recent.outcome) == ("unresolved", "pending")
    assert actions(db, "entry.unresolved")


def test_raw_text_keeps_all_voted_reads(worker_client, registered):
    raw = " | ".join(["MH12AB1234"] * 5)  # 62 characters from read_track
    res = post(worker_client, read(raw_text=raw))
    assert res.status_code == 201 and res.json()["entry"]["plate_raw"] == raw
