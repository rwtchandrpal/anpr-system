"""Helpers shared by backend tests (import as ``from helpers import ...``)."""

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from gate_api.models import AuditLog

PASSWORD = "correct-horse-1"


def login(client: TestClient, username: str, password: str = PASSWORD) -> None:
    response = client.post("/api/auth/login", json={"username": username, "password": password})
    assert response.status_code == 200, response.text


def actions(db: Session, prefix: str = "") -> list[str]:
    """Audit actions written so far in this test, oldest first, optionally filtered."""
    rows = db.scalars(select(AuditLog.action).order_by(AuditLog.id)).all()
    return [a for a in rows if a.startswith(prefix)]
