from datetime import UTC, datetime, timedelta
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient
from helpers import actions
from sqlalchemy.orm import Session

from gate_api.models import Entry
from gate_api.services import images


def test_save_crop_uses_dated_random_name(media_dir: Path):
    when = datetime(2026, 12, 20, 10, tzinfo=UTC)
    a = images.save_crop(np.zeros((20, 60, 3), dtype=np.uint8), when)
    b = images.save_crop(np.zeros((20, 60, 3), dtype=np.uint8), when)
    assert a.startswith("crops/2026/12/20/") and a.endswith(".jpg")
    assert a != b
    assert (media_dir / a).read_bytes()[:2] == b"\xff\xd8"  # JPEG


def test_resolve_refuses_paths_outside_media():
    with pytest.raises(ValueError):
        images.resolve("../secret.txt")


def _entry(db: Session, crop_path: str | None, captured_at: datetime | None = None) -> Entry:
    entry = Entry(
        captured_at=captured_at or datetime.now(UTC),
        source="photo",
        entry_type="unknown",
        decision="check",
        decision_reason="UNREADABLE",
        outcome="pending",
        crop_path=crop_path,
    )
    db.add(entry)
    db.flush()
    return entry


def test_crop_needs_login(client: TestClient, db: Session):
    path = images.save_crop(np.zeros((10, 10, 3), dtype=np.uint8), datetime.now(UTC))
    entry = _entry(db, path)
    assert client.get(f"/api/entries/{entry.id}/crop").status_code == 401


def test_crop_served_to_logged_in_user_and_audited(guard_client: TestClient, db: Session):
    path = images.save_crop(np.zeros((10, 10, 3), dtype=np.uint8), datetime.now(UTC))
    entry = _entry(db, path)
    response = guard_client.get(f"/api/entries/{entry.id}/crop")
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/jpeg"
    assert actions(db, "image.") == ["image.view"]


def test_guard_cannot_see_old_crop(guard_client: TestClient, db: Session):
    path = images.save_crop(np.zeros((10, 10, 3), dtype=np.uint8), datetime.now(UTC))
    entry = _entry(db, path, datetime.now(UTC) - timedelta(days=2))
    assert guard_client.get(f"/api/entries/{entry.id}/crop").status_code == 404


def test_missing_crop_is_404(admin_client: TestClient, db: Session):
    assert admin_client.get(f"/api/entries/{_entry(db, None).id}/crop").status_code == 404
    traversal = _entry(db, "../../etc/passwd")
    assert admin_client.get(f"/api/entries/{traversal.id}/crop").status_code == 404
