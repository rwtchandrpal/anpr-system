import asyncio

import pytest
from helpers import actions
from sqlalchemy import select

from gate_api.models import Entry, RegisteredVehicle
from gate_api.services.events import EventBus, bus, format_sse


def test_bus_fans_out_and_drops_oldest_when_full():
    async def scenario():
        local = EventBus()
        local.bind(asyncio.get_running_loop())
        a, b = local.subscribe(), local.subscribe()
        local.publish("entry.created", {"id": 1})
        await asyncio.sleep(0)
        assert a.get_nowait() == ("entry.created", '{"id": 1}')
        assert b.qsize() == 1
        for i in range(a.maxsize + 5):
            local._fanout("x", str(i))
        assert a.qsize() == a.maxsize
        local.unsubscribe(a)
        assert local.client_count == 1

    asyncio.run(scenario())


def test_publish_without_loop_is_silent():
    EventBus().publish("entry.created", {"id": 1})  # must not raise


def test_format_sse():
    assert format_sse("ping", "{}") == "event: ping\ndata: {}\n\n"


def test_stream_requires_login(client):
    assert client.get("/api/events/stream").status_code == 401
    assert client.get("/api/cameras").status_code == 401


@pytest.fixture
def capture(monkeypatch):
    sent = []
    monkeypatch.setattr(bus, "publish", lambda event, data: sent.append((event, data)))
    return sent


def test_manual_entry(guard_client, db, capture):
    db.add(RegisteredVehicle(plate="MH12AB1234", owner_name="A", category="staff"))
    db.flush()
    res = guard_client.post("/api/entries/manual", json={"plate": "mh 12 ab 1234"})
    assert res.status_code == 201
    body = res.json()
    assert (body["source"], body["plate"], body["decision"]) == ("manual", "MH12AB1234", "allow")
    assert actions(db, "entry.manual")
    assert capture[0][0] == "entry.created"


def test_manual_entry_unknown_plate_is_check(guard_client):
    body = guard_client.post("/api/entries/manual", json={"plate": "KA01MJ2022"}).json()
    assert (body["decision"], body["decision_reason"]) == ("check", "NOT_REGISTERED")


def test_manual_entry_rejects_empty(guard_client, db):
    assert guard_client.post("/api/entries/manual", json={"plate": "--"}).status_code == 422
    assert db.scalars(select(Entry)).all() == []


def test_resolve_publishes_update(guard_client, capture):
    entry = guard_client.post("/api/entries/manual", json={"plate": "KA01MJ2022"}).json()
    res = guard_client.post(f"/api/entries/{entry['id']}/resolve", json={"outcome": "turned_away"})
    assert res.status_code == 200
    assert [e for e, _ in capture] == ["entry.created", "entry.updated"]
