"""PIL-05 security checklist items that code can check."""

import io

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient
from helpers import actions

from gate_api.config import settings
from gate_api.services import recognition
from gate_api.services.ratelimit import LoginLimiter, login_limiter


class Clock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


def test_limiter_blocks_after_max_failures_and_expires():
    clock = Clock()
    lim = LoginLimiter(3, 10, 60, clock)
    for _ in range(3):
        assert lim.retry_after("guard1", "10.0.0.5") == 0
        lim.failed("guard1", "10.0.0.5")
    assert lim.retry_after("guard1", "10.0.0.5") == 60
    clock.now += 30
    assert lim.retry_after("guard1", "10.0.0.5") == 30
    clock.now += 30
    assert lim.retry_after("guard1", "10.0.0.5") == 0


def test_limiter_keys_username_by_ip():
    lim = LoginLimiter(2, 10, 60, Clock())
    lim.failed("guard1", "10.0.0.9")
    lim.failed("guard1", "10.0.0.9")
    assert lim.retry_after("guard1", "10.0.0.9") > 0
    assert lim.retry_after("guard1", "10.0.0.5") == 0  # the guard's own laptop still works
    assert lim.retry_after("admin", "10.0.0.9") == 0


def test_limiter_per_ip_covers_all_usernames():
    lim = LoginLimiter(5, 3, 60, Clock())
    for name in ("a", "b", "c"):
        lim.failed(name, "10.0.0.9")
    assert lim.retry_after("d", "10.0.0.9") > 0


def test_limiter_success_clears_username_count():
    lim = LoginLimiter(2, 10, 60, Clock())
    lim.failed("guard1", "ip")
    lim.succeeded("guard1", "ip")
    lim.failed("guard1", "ip")
    assert lim.retry_after("guard1", "ip") == 0


def test_login_returns_429_after_too_many_failures(client: TestClient, db, make_user):
    make_user("guard9", "guard", password="right-password-123")
    for _ in range(settings.login_max_failures):
        res = client.post("/api/auth/login", json={"username": "guard9", "password": "wrong"})
        assert res.status_code == 401
    # Blocked even with the right password, and the password is not checked.
    res = client.post(
        "/api/auth/login", json={"username": "Guard9 ", "password": "right-password-123"}
    )
    assert res.status_code == 429
    assert int(res.headers["Retry-After"]) > 0
    assert "Try again" in res.json()["detail"]
    login_limiter.clear()
    res = client.post(
        "/api/auth/login", json={"username": "guard9", "password": "right-password-123"}
    )
    assert res.status_code == 200
    assert actions(db, "login_failed").count("login_failed") == settings.login_max_failures


def test_swagger_is_off_by_default(client: TestClient):
    assert settings.api_docs is False
    for path in ("/api/docs", "/api/openapi.json", "/docs", "/openapi.json", "/redoc"):
        assert client.get(path).status_code == 404, path


def test_swagger_can_be_turned_on(monkeypatch):
    from gate_api.main import create_app

    monkeypatch.setattr(settings, "api_docs", True)
    app = create_app()
    app.state.engine = object()  # skip model loading; lifespan is not run here
    assert app.docs_url == "/api/docs" and app.openapi_url == "/api/openapi.json"


def _png(width: int, height: int) -> bytes:
    ok, buf = cv2.imencode(".png", np.zeros((height, width, 3), np.uint8))
    assert ok
    return buf.tobytes()


def _jpeg(width: int, height: int) -> bytes:
    ok, buf = cv2.imencode(".jpg", np.zeros((height, width, 3), np.uint8))
    assert ok
    return buf.tobytes()


@pytest.mark.parametrize("make", [_png, _jpeg])
def test_image_size_reads_header(make):
    assert recognition.image_size(make(64, 32)) == (64, 32)


def test_image_size_of_garbage_is_none():
    assert recognition.image_size(b"\xff\xd8\xff\xe0\x00") is None
    assert recognition.image_size(b"\x89PNG\r\n\x1a\nshort") is None


def test_huge_image_refused_before_decoding(monkeypatch):
    monkeypatch.setattr(settings, "max_image_megapixels", 1)
    with pytest.raises(recognition.BadImage, match="too large"):
        recognition.decode_image(_png(1001, 1000))
    assert recognition.decode_image(_png(1000, 1000)).shape == (1000, 1000, 3)


def test_huge_photo_upload_gives_400_not_500(guard_client, monkeypatch):
    monkeypatch.setattr(settings, "max_image_megapixels", 1)
    res = guard_client.post(
        "/api/recognitions", files={"photo": ("big.png", io.BytesIO(_png(1200, 1000)), "image/png")}
    )
    assert res.status_code in (400, 422), res.text
    assert "too large" in res.text


def test_unexpected_error_gives_plain_500_without_trace():
    from gate_api.main import create_app

    app = create_app()
    app.state.engine = object()

    @app.get("/api/boom")
    def boom():
        raise RuntimeError("secret detail /srv/path line 42")

    res = TestClient(app, raise_server_exceptions=False).get("/api/boom")
    assert res.status_code == 500
    assert res.json() == {"detail": "Internal error"}
    assert "secret" not in res.text and "Traceback" not in res.text


class _Req:
    def __init__(self, peer, xff=None):
        self.client = type("C", (), {"host": peer})() if peer else None
        self.headers = {"x-forwarded-for": xff} if xff else {}


@pytest.mark.parametrize(
    ("trusted", "peer", "xff", "expected"),
    [
        ("", "10.0.0.5", "1.2.3.4", "10.0.0.5"),  # no proxy trusted: header ignored
        ("172.30.0.10", "10.0.0.5", "1.2.3.4", "10.0.0.5"),  # header from a stranger ignored
        ("172.30.0.10", "172.30.0.10", "192.168.1.7", "192.168.1.7"),
        # A client can put anything on the left; take the right-most untrusted hop.
        ("172.30.0.10", "172.30.0.10", "6.6.6.6, 192.168.1.7", "192.168.1.7"),
        ("172.30.0.0/24", "172.30.0.10", "192.168.1.7, 172.30.0.3", "192.168.1.7"),
        ("172.30.0.10", "172.30.0.10", None, "172.30.0.10"),
        ("172.30.0.10", "172.30.0.10", "not-an-ip", "172.30.0.10"),
        ("172.30.0.10", None, "1.2.3.4", None),
    ],
)
def test_client_ip_behind_proxy(monkeypatch, trusted, peer, xff, expected):
    from gate_api import security

    monkeypatch.setattr(settings, "trusted_proxies", trusted)
    assert security.client_ip(_Req(peer, xff)) == expected
