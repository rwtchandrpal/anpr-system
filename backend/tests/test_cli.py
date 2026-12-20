import io
from contextlib import contextmanager

from sqlalchemy.orm import Session

from gate_api import cli
from gate_api import db as database
from gate_api.models import User
from gate_api.security import verify_password


def _use_test_session(monkeypatch, db: Session) -> None:
    @contextmanager
    def _session():
        yield db

    monkeypatch.setattr(database, "session_factory", lambda: _session)


def test_create_admin(monkeypatch, db: Session, capsys):
    _use_test_session(monkeypatch, db)
    monkeypatch.setattr("sys.stdin", io.StringIO("admin-pass-1\n"))
    assert cli.main(["create-admin", "--username", "boss", "--password-stdin"]) == 0
    user = db.query(User).filter_by(username="boss").one()
    assert user.role == "admin"
    assert verify_password(user.password_hash, "admin-pass-1")
    assert "Created admin 'boss'" in capsys.readouterr().out


def test_create_admin_rejects_short_password(monkeypatch, db: Session):
    _use_test_session(monkeypatch, db)
    monkeypatch.setattr("sys.stdin", io.StringIO("short\n"))
    assert cli.main(["create-admin", "--username", "boss", "--password-stdin"]) == 1
    assert db.query(User).filter_by(username="boss").count() == 0
