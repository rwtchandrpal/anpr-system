"""End-to-end (MVP-41): real pretrained models + API + Postgres.

Uploads synthetic photos (drawn at test time, no real plates) for a registered and an
unregistered plate and checks the decisions and the saved entries. Skipped when ONNX Runtime
or the model files are missing, unless REQUIRE_MODELS=1 (set in CI), which makes it fail.
"""

import importlib.util
import os
from pathlib import Path

import cv2
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from gate_api.models import AuditLog, Entry, RegisteredVehicle

ROOT = Path(__file__).resolve().parents[2]
MODEL_DIR = Path(os.environ.get("MODEL_DIR", ROOT / "models"))


def _plate_scene(text: str):
    spec = importlib.util.spec_from_file_location("synthetic", ROOT / "core/tests/synthetic.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.plate_scene(text)


@pytest.fixture(scope="module")
def real_pipeline():
    required = os.environ.get("REQUIRE_MODELS") == "1"
    try:
        import onnxruntime  # noqa: F401

        from anpr_core.models import load_pipeline

        return load_pipeline(MODEL_DIR)
    except Exception as exc:
        if required:
            raise
        pytest.skip(f"real models not available: {exc}")


@pytest.fixture
def reader(real_pipeline):
    """Replaces the fake reader used by the ``client`` fixture."""
    return real_pipeline


def _upload(client: TestClient, text: str) -> dict:
    ok, data = cv2.imencode(".jpg", _plate_scene(text))
    assert ok
    response = client.post(
        "/api/recognitions", files={"photo": (f"{text}.jpg", data.tobytes(), "image/jpeg")}
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_registered_and_unregistered_photos(guard_client: TestClient, db: Session, media_dir):
    db.add(RegisteredVehicle(plate="MH12AB1234", owner_name="Test", category="staff"))
    db.flush()

    allowed = _upload(guard_client, "MH12AB1234")
    assert (allowed["decision"], allowed["decision_reason"], allowed["outcome"]) == (
        "allow",
        "REGISTERED",
        "auto_allowed",
    )

    visitor = _upload(guard_client, "22BH1234AA")
    assert (visitor["decision"], visitor["decision_reason"], visitor["entry_type"]) == (
        "check",
        "NOT_REGISTERED",
        "visitor",
    )

    for body in (allowed, visitor):
        entry = db.get(Entry, body["id"])
        assert entry.plate_raw and entry.model_version == "det-oim-yolov9t384-v1+ocr-fpo-cctxs-v2"
        assert set(entry.latency_ms) >= {"detect", "ocr"}
        assert (media_dir / entry.crop_path).is_file()

    # The guard resolves the visitor; it is saved with purpose and audited.
    purposes = guard_client.get("/api/purposes").json()
    resolved = guard_client.post(
        f"/api/entries/{visitor['id']}/resolve",
        json={"outcome": "allowed", "purpose_id": purposes[0]["id"]},
    ).json()
    assert resolved["outcome"] == "allowed"
    assert db.query(AuditLog).filter_by(action="entry.resolve").count() == 1

    today = guard_client.get("/api/entries").json()
    assert [e["id"] for e in today["items"]] == [visitor["id"], allowed["id"]]
