from fastapi.testclient import TestClient
from helpers import PASSWORD, actions, login
from sqlalchemy.orm import Session

from gate_api.models import AuditLog, User


def test_admin_creates_guard_who_can_log_in(admin_client: TestClient, client: TestClient):
    response = admin_client.post(
        "/api/users",
        json={"username": "guard2", "password": "guard-pass-1", "role": "guard"},
    )
    assert response.status_code == 201
    assert response.json()["role"] == "guard"
    names = [u["username"] for u in admin_client.get("/api/users").json()]
    assert names == ["admin1", "guard2"]

    admin_client.post("/api/auth/logout")
    login(client, "guard2", "guard-pass-1")
    assert client.get("/api/auth/me").json()["username"] == "guard2"


def test_duplicate_username_rejected(admin_client: TestClient):
    response = admin_client.post(
        "/api/users", json={"username": "admin1", "password": PASSWORD, "role": "guard"}
    )
    assert response.status_code == 409


def test_create_validates_input(admin_client: TestClient):
    bad = [
        {"username": "ab", "password": PASSWORD, "role": "guard"},
        {"username": "Guard Two", "password": PASSWORD, "role": "guard"},
        {"username": "guard2", "password": "short", "role": "guard"},
        {"username": "guard2", "password": PASSWORD, "role": "root"},
    ]
    for body in bad:
        assert admin_client.post("/api/users", json=body).status_code == 422, body


def test_deactivated_user_session_stops_working(
    admin_client: TestClient, make_user
):
    from fastapi.testclient import TestClient as TC

    from gate_api.main import app

    guard = make_user("guard1")
    with TC(app, base_url="https://testserver") as guard_client:
        login(guard_client, "guard1")
        assert guard_client.get("/api/auth/me").status_code == 200

        response = admin_client.patch(f"/api/users/{guard.id}", json={"is_active": False})
        assert response.status_code == 200
        assert response.json()["is_active"] is False
        assert guard_client.get("/api/auth/me").status_code == 401


def test_reset_password(admin_client: TestClient, client: TestClient, make_user, db: Session):
    guard = make_user("guard1")
    response = admin_client.patch(f"/api/users/{guard.id}", json={"password": "new-pass-123"})
    assert response.status_code == 200
    row = db.query(AuditLog).filter_by(action="user.update").one()
    assert row.after["password_reset"] is True
    assert "password_hash" not in row.after and "new-pass-123" not in str(row.after)

    admin_client.post("/api/auth/logout")
    response = client.post("/api/auth/login", json={"username": "guard1", "password": PASSWORD})
    assert response.status_code == 401
    login(client, "guard1", "new-pass-123")


def test_admin_cannot_deactivate_or_demote_self(admin_client: TestClient, db: Session):
    admin = db.query(User).filter_by(username="admin1").one()
    for body in ({"is_active": False}, {"role": "guard"}):
        assert admin_client.patch(f"/api/users/{admin.id}", json=body).status_code == 400


def test_unknown_user_404(admin_client: TestClient):
    assert admin_client.patch("/api/users/999999", json={"display_name": "x"}).status_code == 404


def test_user_changes_are_audited(admin_client: TestClient, db: Session):
    admin_client.post(
        "/api/users", json={"username": "guard2", "password": PASSWORD, "role": "guard"}
    )
    guard = db.query(User).filter_by(username="guard2").one()
    admin_client.patch(f"/api/users/{guard.id}", json={"display_name": "Ravi"})
    assert actions(db, "user.") == ["user.create", "user.create", "user.update"]
    row = db.query(AuditLog).filter_by(action="user.update").one()
    assert row.before["display_name"] is None and row.after["display_name"] == "Ravi"
