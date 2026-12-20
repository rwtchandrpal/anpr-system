from datetime import UTC, datetime

import pytest
from helpers import actions

from gate_api.models import Entry, VisitPurpose

# 2026-12-10 09:30 IST = 04:00 UTC; 2026-12-11 00:30 IST = 2026-12-10 19:00 UTC (next local day).
T1 = datetime(2026, 12, 10, 4, 0, tzinfo=UTC)
T2 = datetime(2026, 12, 10, 19, 0, tzinfo=UTC)
RANGE = {"from": "2026-12-10", "to": "2026-12-11"}


@pytest.fixture
def seeded(db):
    delivery = VisitPurpose(label="Courier test", sort_order=9)
    db.add(delivery)
    db.flush()

    def add(when, entry_type, decision, outcome, purpose=None):
        db.add(
            Entry(
                captured_at=when,
                source="photo",
                entry_type=entry_type,
                decision=decision,
                decision_reason="X",
                outcome=outcome,
                frames_used=1,
                purpose_id=purpose,
            )
        )

    add(T1, "registered", "allow", "auto_allowed")
    add(T1, "registered", "allow", "auto_allowed")
    add(T1, "visitor", "check", "allowed", delivery.id)
    add(T2, "visitor", "check", "allowed", delivery.id)
    add(T2, "visitor", "check", "turned_away")
    add(T2, "unknown", "check", "allowed")
    add(datetime(2026, 12, 1, 4, tzinfo=UTC), "visitor", "check", "allowed")  # out of range
    db.flush()


def test_summary_matches_hand_count(admin_client, seeded):
    data = admin_client.get("/api/reports/summary", params=RANGE).json()
    assert data["total"] == 6
    assert data["by_type"] == {"registered": 2, "visitor": 3, "unknown": 1}
    assert data["by_decision"] == {"allow": 2, "check": 4}
    assert data["by_outcome"]["allowed"] == 3


def test_daily_uses_local_days(admin_client, seeded):
    rows = admin_client.get("/api/reports/daily", params=RANGE).json()
    assert [(r["day"], r["registered"], r["visitor"], r["unknown"], r["total"]) for r in rows] == [
        ("2026-12-10", 2, 1, 0, 3),
        ("2026-12-11", 0, 2, 1, 3),
    ]


def test_daily_includes_quiet_days(admin_client, seeded):
    rows = admin_client.get("/api/reports/daily", params={"from": "2026-12-09", "to": "2026-12-12"})
    days = [(r["day"], r["total"]) for r in rows.json()]
    assert days == [("2026-12-09", 0), ("2026-12-10", 3), ("2026-12-11", 3), ("2026-12-12", 0)]


def test_hourly_has_24_local_hours(admin_client, seeded):
    rows = admin_client.get("/api/reports/hourly", params=RANGE).json()
    assert len(rows) == 24
    counts = {r["hour"]: r["count"] for r in rows if r["count"]}
    assert counts == {9: 3, 0: 3}  # 09:30 and 00:30 IST


def test_purposes(admin_client, seeded):
    rows = admin_client.get("/api/reports/purposes", params=RANGE).json()
    assert rows == [{"purpose": "Courier test", "count": 2}]  # unknown type is not a visitor


def test_csv_download_is_audited(admin_client, db, seeded):
    res = admin_client.get("/api/reports/daily", params=RANGE | {"format": "csv"})
    assert res.status_code == 200 and res.headers["content-type"].startswith("text/csv")
    lines = res.content.decode("utf-8-sig").splitlines()
    assert lines[0] == "day,registered,visitor,unknown,total" and lines[1] == "2026-12-10,2,1,0,3"
    assert "report.export" in actions(db, "report.")


def test_bad_ranges(admin_client):
    assert (
        admin_client.get(
            "/api/reports/summary", params={"from": "2026-12-11", "to": "2026-12-10"}
        ).status_code
        == 422
    )
    assert (
        admin_client.get(
            "/api/reports/summary", params={"from": "2024-01-01", "to": "2026-12-10"}
        ).status_code
        == 422
    )
    assert admin_client.get("/api/reports/summary").status_code == 200  # default: last 30 days
