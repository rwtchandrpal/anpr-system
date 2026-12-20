import json
from urllib.parse import parse_qs

import httpx

from gate_worker.client import ApiClient, Pending

TOKEN = "worker-token-0123456789abcdef"


def make(handler, **kw) -> ApiClient:
    return ApiClient("http://api", TOKEN, transport=httpx.MockTransport(handler), **kw)


def test_posts_read_and_crop_with_token():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["auth"] = request.headers["authorization"]
        seen["body"] = request.content
        return httpx.Response(201, json={"created": True})

    client = make(handler)
    assert client.post_once(Pending({"track_key": "1:a:1"}, b"\xff\xd8\xffjpeg")) == "sent"
    assert seen["auth"] == f"Bearer {TOKEN}"
    assert b'"track_key": "1:a:1"' in seen["body"] and b"\xff\xd8\xffjpeg" in seen["body"]


def test_outcomes_by_status():
    for status, expected in [
        (200, "sent"),
        (201, "sent"),
        (422, "drop"),
        (401, "retry"),
        (429, "retry"),
        (500, "retry"),
        (503, "retry"),
    ]:
        client = make(lambda r, s=status: httpx.Response(s))
        assert client.post_once(Pending({}, None)) == expected, status


def test_network_error_is_retry():
    def handler(request):
        raise httpx.ConnectError("down")

    assert make(handler).post_once(Pending({}, None)) == "retry"


def test_offline_queue_survives_outage_in_order():
    up = {"ok": False}
    received = []

    def handler(request: httpx.Request) -> httpx.Response:
        if not up["ok"]:
            raise httpx.ConnectError("down")
        form = parse_qs(request.content.decode())  # no file: sent url-encoded
        received.append(json.loads(form["read"][0])["n"])
        return httpx.Response(201)

    client = make(handler, max_backoff=0.05).start()
    for n in range(5):
        client.submit({"n": n}, None)
    assert not client.drain(timeout=0.3)  # API down: nothing sent, nothing lost
    assert len(client.queue) == 5
    up["ok"] = True
    assert client.drain(timeout=5)
    client.stop()
    assert received == [0, 1, 2, 3, 4] and client.sent == 5 and client.dropped == 0


def test_full_queue_drops_oldest():
    client = make(lambda r: httpx.Response(201), queue_max=2)  # not started
    for n in range(3):
        client.submit({"n": n}, None)
    assert [p.read["n"] for p in client.queue] == [1, 2] and client.dropped == 1


def test_heartbeat():
    client = make(lambda r: httpx.Response(204))
    assert client.heartbeat({"camera_id": 1})

    def down(request):
        raise httpx.ConnectError("down")

    assert not make(down).heartbeat({"camera_id": 1})


def test_unexpected_error_does_not_kill_sender():
    calls = {"n": 0}

    def handler(request):
        calls["n"] += 1
        if calls["n"] == 1:
            raise RuntimeError("bug")
        return httpx.Response(201)

    client = make(handler, max_backoff=0.05).start()
    client.submit({"n": 1}, None)
    assert client.drain(timeout=5)
    client.stop()
    assert client.sent == 1
