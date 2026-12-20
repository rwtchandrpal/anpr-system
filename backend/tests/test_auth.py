from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from helpers import PASSWORD, actions, login
from sqlalchemy import select
from sqlalchemy.orm import Session

from gate_api import security
from gate_api.models import AuditLog, UserSession


def test_password_hash_is_argon2id():
    hashed = security.hash_password("secret-pass")
    assert hashed.startswith("$argon2id$")
    assert security.verify_password(hashed, "secret-pass")
    assert not security.verify_password(hashed, "wrong")
    assert not security.verify_password("not-a-hash", "secret-pass")


def test_login_sets_httponly_cookie_and_me_works(client: TestClient, make_user, db: Session):
    make_user("guard1")
    response = client.post("/api/auth/login", json={"username": "guard1", "password": PASSWORD})
    assert response.status_code == 200
    assert response.json()["role"] == "guard"
    cookie = response.headers["set-cookie"].lower()
    assert "httponly" in cookie and "secure" in cookie and "samesite=strict" in cookie

    me = client.get("/api/auth/me")
    assert me.status_code == 200
    assert me.json()["username"] == "guard1"
    # Only the token's hash is stored.
    token = client.cookies[security.COOKIE_NAME]
    assert db.get(UserSession, token) is None
    assert actions(db, "login") == ["login"]


def test_wrong_password_fails_and_is_audited(client: TestClient, make_user, db: Session):
    make_user("guard1")
    response = client.post("/api/auth/login", json={"username": "guard1", "password": "nope"})
    assert response.status_code == 401
    assert client.get("/api/auth/me").status_code == 401
    assert actions(db, "login") == ["login_failed"]


def test_unknown_user_gets_same_error(client: TestClient):
    response = client.post("/api/auth/login", json={"username": "ghost", "password": "x"})
    assert response.status_code == 401
    assert response.json()["detail"] == "Wrong username or password"


def test_inactive_user_cannot_log_in(client: TestClient, make_user, db: Session):
    user = make_user("guard1")
    user.is_active = False
    db.flush()
    response = client.post("/api/auth/login", json={"username": "guard1", "password": PASSWORD})
    assert response.status_code == 401


def test_logout_ends_session(guard_client: TestClient, db: Session):
    assert guard_client.post("/api/auth/logout").status_code == 204
    assert db.scalars(select(UserSession)).all() == []
    assert guard_client.get("/api/auth/me").status_code == 401


def test_expired_session_is_rejected(guard_client: TestClient, db: Session):
    session = db.scalars(select(UserSession)).one()
    session.last_seen_at = datetime.now(UTC) - timedelta(hours=13)
    db.flush()
    assert guard_client.get("/api/auth/me").status_code == 401
    assert db.scalars(select(UserSession)).all() == []


def test_guard_gets_403_on_admin_routes(guard_client: TestClient):
    assert guard_client.get("/api/users").status_code == 403


def test_not_logged_in_gets_401(client: TestClient):
    assert client.get("/api/users").status_code == 401


def test_foreign_origin_write_is_rejected(client: TestClient, make_user):
    make_user("guard1")
    response = client.post(
        "/api/auth/login",
        json={"username": "guard1", "password": PASSWORD},
        headers={"Origin": "https://evil.example"},
    )
    assert response.status_code == 403


def test_same_origin_and_dev_origin_writes_allowed(client: TestClient, make_user):
    make_user("guard1")
    for origin in ("https://testserver", "http://localhost:5173"):
        response = client.post(
            "/api/auth/login",
            json={"username": "guard1", "password": PASSWORD},
            headers={"Origin": origin},
        )
        assert response.status_code == 200, origin


def test_login_audit_has_no_password(client: TestClient, make_user, db: Session):
    make_user("guard1")
    login(client, "guard1")
    for row in db.scalars(select(AuditLog)).all():
        assert PASSWORD not in str(row.after) and PASSWORD not in str(row.before)
