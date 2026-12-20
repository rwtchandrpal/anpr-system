from datetime import UTC, date, datetime, timedelta

import pytest
from helpers import actions, plate_read
from sqlalchemy import select, text

from gate_api.models import AuditLog, Entry, RegisteredVehicle
from gate_api.services import entries as entry_service
from gate_api.services import search
from gate_api.services.search import ocr_distance

NOW = datetime.now(UTC)


def vehicle(db, plate: str, status: str = "active") -> RegisteredVehicle:
    v = RegisteredVehicle(plate=plate, owner_name="Owner", category="staff", status=status)
    if status == "blocked":
        v.block_reason = "test"
    db.add(v)
    db.flush()
    return v


def entry(db, plate: str, when: datetime = NOW, **kw) -> Entry:
    fields = {
        "source": "photo",
        "decision": "check",
        "decision_reason": "NOT_REGISTERED",
        "entry_type": "visitor",
        "outcome": "pending",
        "frames_used": 1,
    } | kw
    e = Entry(captured_at=when, plate_normalized=plate, **fields)
    db.add(e)
    db.flush()
    return e


class TestOcrDistance:
    def test_lookalikes_cost_half(self):
        assert ocr_distance("MH12AB1234", "MH12A81234") == 0.5
        assert ocr_distance("MH12AB1234", "MH12AX1234") == 1.0

    def test_insert_delete(self):
        assert ocr_distance("MH12AB1234", "MH12AB123") == 1.0
        assert ocr_distance("", "AB") == 2.0
        assert ocr_distance("KA01", "KA01") == 0.0


class TestSearchApi:
    @pytest.fixture
    def rows(self, db):
        return {
            "a": entry(db, "MH12AB1234"),
            "b": entry(db, "MH12AB9999"),
            "c": entry(
                db,
                "KA01MJ2022",
                decision="allow",
                decision_reason="REGISTERED",
                entry_type="registered",
                outcome="auto_allowed",
            ),
        }

    def search(self, client, **params):
        res = client.get("/api/entries", params=params)
        assert res.status_code == 200, res.text
        body = res.json()
        return body["match"], [e["plate"] for e in body["items"]], body["total"]

    def test_exact(self, admin_client, rows):
        assert self.search(admin_client, q="mh 12 ab 1234") == ("exact", ["MH12AB1234"], 1)

    def test_partial(self, admin_client, rows):
        match, plates, total = self.search(admin_client, q="AB")  # < 3 chars: exact only
        assert (match, total) == ("exact", 0)
        match, plates, _ = self.search(admin_client, q="12AB")
        assert match == "partial" and set(plates) == {"MH12AB1234", "MH12AB9999"}

    def test_fuzzy_finds_misread(self, admin_client, rows):
        match, plates, _ = self.search(admin_client, q="MH12A81234")
        assert match == "fuzzy" and plates[0] == "MH12AB1234"

    def test_nothing_found(self, admin_client, rows):
        assert self.search(admin_client, q="ZZ99ZZ9999")[0] == "none"

    def test_filters_combine_with_search(self, admin_client, rows):
        assert self.search(admin_client, q="12AB", decision="allow")[2] == 0
        assert self.search(admin_client, entry_type="registered")[1] == ["KA01MJ2022"]

    def test_search_is_audited(self, admin_client, db, rows):
        self.search(admin_client, q="MH12")
        row = db.scalars(
            select(AuditLog).where(AuditLog.action == "entry.search").order_by(AuditLog.id.desc())
        ).first()
        assert row.after["q"] == "MH12" and row.after["match"] == "partial"
        count = len(actions(db, "entry.search"))
        self.search(admin_client)  # no query: not audited
        assert len(actions(db, "entry.search")) == count

    def test_guard_search_is_today_only(self, guard_client, db, rows):
        entry(db, "MH12AB1234", when=NOW - timedelta(days=3))
        assert self.search(guard_client, q="MH12AB1234")[2] == 1


def test_trigram_index_is_used(db):
    entry(db, "MH12AB1234")
    db.execute(text("SET LOCAL enable_seqscan = off"))
    plan = (
        db.execute(text("EXPLAIN SELECT id FROM entries WHERE plate % 'MH12A81234'"))
        .scalars()
        .all()
    )
    assert any("ix_entries_plate_trgm" in line for line in plan), plan
    plan = (
        db.execute(text("EXPLAIN SELECT id FROM registered_vehicles WHERE plate % 'MH12A81234'"))
        .scalars()
        .all()
    )
    assert any("ix_registered_vehicles_plate_trgm" in line for line in plan), plan


class TestSuggestion:
    def create(self, db, text_: str, confidence: float = 0.95) -> Entry:
        return entry_service.create_from_read(
            db,
            plate_read(text_, confidence),
            source="photo",
            captured_at=NOW,
            today=date.today(),
        )

    def test_near_match_gives_check_with_suggestion(self, db):
        v = vehicle(db, "MH12AB1234")
        e = self.create(db, "MH12AB1284")  # one digit misread, still a valid plate
        assert (e.decision, e.decision_reason) == ("check", "NOT_REGISTERED")
        assert e.suggested_vehicle_id == v.id
        assert e.vehicle_id is None  # a suggestion never links or allows

    def test_lookalike_misread_is_suggested_not_allowed(self, db):
        v = vehicle(db, "MH12AB1234")
        e = self.create(db, "MH12A81234")
        assert e.decision == "check" and e.suggested_vehicle_id == v.id

    def test_two_equally_close_vehicles_give_no_suggestion(self, db):
        vehicle(db, "MH12AB1235")
        vehicle(db, "MH12AB1236")
        assert self.create(db, "MH12AB1237").suggested_vehicle_id is None

    def test_far_plate_gives_no_suggestion(self, db):
        vehicle(db, "MH12AB1234")
        assert self.create(db, "KA01MJ2022").suggested_vehicle_id is None

    def test_exact_match_is_not_a_suggestion(self, db):
        vehicle(db, "MH12AB1234", status="blocked")
        e = self.create(db, "MH12AB1234")
        assert e.decision_reason == "BLOCKED" and e.suggested_vehicle_id is None

    def test_allow_has_no_suggestion(self, db):
        vehicle(db, "MH12AB1234")
        vehicle(db, "MH12AB1235")
        e = self.create(db, "MH12AB1234")
        assert e.decision == "allow" and e.suggested_vehicle_id is None

    def test_suggestion_error_does_not_break_entry(self, db, monkeypatch):
        vehicle(db, "MH12AB1234")

        def boom(*a, **k):
            raise RuntimeError("search down")

        monkeypatch.setattr(search, "suggest_vehicle", boom)
        e = self.create(db, "MH12AB1284")
        assert e.id and e.decision == "check" and e.suggested_vehicle_id is None

    def test_correction_updates_suggestion(self, db, guard_client):
        v = vehicle(db, "MH12AB1234")
        e = self.create(db, "KA01MJ2022")
        body = guard_client.patch(f"/api/entries/{e.id}/plate", json={"plate": "MH12AB1284"}).json()
        assert body["suggested_vehicle"]["plate"] == v.plate
        body = guard_client.patch(f"/api/entries/{e.id}/plate", json={"plate": "MH12AB1234"}).json()
        assert body["decision"] == "allow" and body["suggested_vehicle"] is None

    def test_manual_entry_suggests(self, db, guard_client):
        vehicle(db, "MH12AB1234")
        body = guard_client.post("/api/entries/manual", json={"plate": "MH12AB1284"}).json()
        assert body["decision"] == "check" and body["suggested_vehicle"]["plate"] == "MH12AB1234"
