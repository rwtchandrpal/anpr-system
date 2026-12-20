from datetime import UTC, datetime, timedelta

from helpers import actions, login

from gate_api.models import Entry, SettingRow
from gate_api.services import images, retention
from gate_api.services.csvout import cell
from gate_api.services.settings import confidence_threshold

NOW = datetime.now(UTC)


class TestSettings:
    def test_get_defaults(self, admin_client):
        data = admin_client.get("/api/settings").json()
        assert data["confidence_threshold"] == 0.8 and data["duplicate_window_seconds"] == 120

    def test_update_takes_effect_and_is_audited(self, admin_client, db):
        res = admin_client.patch("/api/settings", json={"confidence_threshold": 0.9})
        assert res.status_code == 200 and res.json()["confidence_threshold"] == 0.9
        assert confidence_threshold(db) == 0.9  # no restart needed
        assert db.get(SettingRow, "confidence_threshold").value == 0.9
        assert "settings.update" in actions(db, "settings")
        before = len(actions(db, "settings"))
        admin_client.patch("/api/settings", json={"confidence_threshold": 0.9})  # no change
        assert len(actions(db, "settings")) == before

    def test_limits(self, admin_client):
        for body in (
            {"confidence_threshold": 0.2},
            {"confidence_threshold": 1.0},
            {"unresolved_after_minutes": 0},
            {"unknown_key": 1},
        ):
            assert admin_client.patch("/api/settings", json=body).status_code == 422, body


class TestPurposes:
    def test_add_rename_hide_reorder(self, admin_client, db):
        res = admin_client.post("/api/purposes", json={"label": "Parent visit", "sort_order": 0})
        assert res.status_code == 201
        pid = res.json()["id"]
        pick_list = lambda: [p["label"] for p in admin_client.get("/api/purposes").json()]  # noqa: E731
        assert pick_list()[0] == "Parent visit"  # sort_order 0 puts it first
        admin_client.patch(f"/api/purposes/{pid}", json={"label": "Parent meeting"})
        assert "Parent meeting" in pick_list()
        admin_client.patch(f"/api/purposes/{pid}", json={"is_active": False})
        assert "Parent meeting" not in pick_list()  # hidden from the guard pick-list
        all_ = admin_client.get("/api/purposes/all").json()
        assert any(p["id"] == pid and not p["is_active"] for p in all_)
        assert actions(db, "purpose.") == ["purpose.create", "purpose.update", "purpose.update"]

    def test_duplicate_and_missing(self, admin_client):
        assert admin_client.post("/api/purposes", json={"label": "Delivery"}).status_code == 409
        assert (
            admin_client.patch("/api/purposes/99999", json={"is_active": False}).status_code == 404
        )


class TestAuditViewer:
    def test_filter_by_action_and_user(self, admin_client, make_user, db):
        guard = make_user("guardx")
        admin_client.patch("/api/settings", json={"duplicate_window_seconds": 60})
        page = admin_client.get("/api/audit", params={"action": "settings"}).json()
        assert page["total"] >= 1 and page["items"][0]["action"] == "settings.update"
        assert page["items"][0]["username"] == "admin1"
        mine = admin_client.get("/api/audit", params={"user_id": guard.id}).json()
        assert all(i["user_id"] == guard.id for i in mine["items"])


def entry(db, **kw):
    fields = {
        "captured_at": NOW,
        "source": "photo",
        "plate_normalized": "MH12AB1234",
        "plate_raw": "=MH12AB1234",
        "decision": "check",
        "decision_reason": "NOT_REGISTERED",
        "entry_type": "visitor",
        "outcome": "pending",
        "frames_used": 1,
        "confidence": 0.91,
        "model_version": "det+ocr",
    } | kw
    e = Entry(**fields)
    db.add(e)
    db.flush()
    return e


class TestExport:
    def test_csv_with_and_without_reads(self, admin_client, db):
        entry(db)
        res = admin_client.get("/api/entries/export.csv")
        assert res.status_code == 200
        text = res.content.decode("utf-8")
        assert text.startswith("\ufeffid,captured_at")
        assert "plate_raw" not in text.splitlines()[0]
        text = admin_client.get("/api/entries/export.csv", params={"include_reads": True}).text
        header, row = text.lstrip("\ufeff").splitlines()[:2]
        assert "plate_raw" in header and "'=MH12AB1234" in row  # formula-safe
        assert actions(db, "entry.export") == ["entry.export", "entry.export"]

    def test_export_uses_search(self, admin_client, db):
        entry(db)
        entry(db, plate_normalized="KA01MJ2022")
        lines = admin_client.get("/api/entries/export.csv", params={"q": "KA01"}).text.splitlines()
        assert len(lines) == 2 and "KA01MJ2022" in lines[1]

    def test_guard_cannot_export(self, guard_client):
        assert guard_client.get("/api/entries/export.csv").status_code == 403


def test_cell_escapes_formulas():
    assert cell("=1+1") == "'=1+1" and cell("@x") == "'@x" and cell("-5") == "-5"
    assert cell(None) == "" and cell(["a", "b"]) == "a b"


def test_entry_detail_has_audit_trail_for_admin_only(admin_client, make_user, db):
    e = entry(db)
    admin_client.patch(f"/api/entries/{e.id}/plate", json={"plate": "MH12AB1235"})
    trail = admin_client.get(f"/api/entries/{e.id}").json()["audit"]
    assert [a["action"] for a in trail] == ["entry.correct_plate"]
    assert trail[0]["username"] == "admin1"
    make_user("guard2", "guard")
    login(admin_client, "guard2")  # same client, now a guard
    assert admin_client.get(f"/api/entries/{e.id}").json()["audit"] is None


class TestRetention:
    def test_zero_days_deletes_files_keeps_text(self, db, media_dir):
        import numpy as np

        path = images.save_crop(np.zeros((10, 30, 3), np.uint8), NOW)
        e = entry(db, crop_path=path, captured_at=NOW - timedelta(seconds=5))
        result = retention.run(db, now=NOW, days=0)
        assert (result.entries, result.files_deleted) == (1, 1)
        assert e.crop_path is None and e.plate_normalized == "MH12AB1234"
        assert not (media_dir / path).exists()
        assert "retention.run" in actions(db, "retention")

    def test_recent_images_are_kept(self, db, media_dir):
        import numpy as np

        path = images.save_crop(np.zeros((10, 30, 3), np.uint8), NOW)
        entry(db, crop_path=path)
        assert retention.run(db, now=NOW, days=30).entries == 0
        assert (media_dir / path).exists()

    def test_missing_file_still_clears_path(self, db):
        e = entry(db, crop_path="crops/2020/01/01/gone.jpg", captured_at=NOW - timedelta(days=99))
        assert retention.run(db, now=NOW, days=30).missing == 1 and e.crop_path is None

    def test_disk_status(self, media_dir, monkeypatch):
        status = retention.disk_status(str(media_dir))
        assert status["free_gb"] is not None and isinstance(status["low"], bool)
        monkeypatch.setattr(retention, "LOW_DISK_BYTES", 10**18)
        assert retention.disk_status(str(media_dir))["low"] is True


def test_health_reports_disk(client):
    assert "disk" in client.get("/api/health").json()
