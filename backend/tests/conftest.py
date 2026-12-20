"""Shared test fixtures.

Database tests run against a real PostgreSQL (the schema uses Postgres-only features).
Start one with ``docker compose up -d db`` and create the test database once:
``docker compose exec db psql -U gate -c "create database gate_test"``.

``TEST_DATABASE_URL`` picks the database. If it is unreachable, DB tests are skipped,
unless ``REQUIRE_DB=1`` (set in CI), in which case they fail.
"""

import os
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import TYPE_CHECKING

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from helpers import PASSWORD, FakeReader, login, plate_read
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

if TYPE_CHECKING:
    from gate_api.models import User

TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+psycopg://gate:change-me@localhost:5432/gate_test"
)
ALEMBIC_INI = Path(__file__).resolve().parents[1] / "alembic.ini"


def alembic_config(url: str) -> Config:
    config = Config(str(ALEMBIC_INI))
    config.set_main_option("sqlalchemy.url", url)
    return config


@pytest.fixture(scope="session")
def db_engine() -> Iterator[Engine]:
    engine = create_engine(TEST_DATABASE_URL)
    try:
        with engine.connect():
            pass
    except OperationalError as exc:
        engine.dispose()
        if os.environ.get("REQUIRE_DB") == "1":
            raise
        pytest.skip(f"Test database not reachable ({TEST_DATABASE_URL}): {exc.orig}")
    with engine.begin() as conn:
        conn.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public"))
    command.upgrade(alembic_config(TEST_DATABASE_URL), "head")
    yield engine
    engine.dispose()


@pytest.fixture
def db(db_engine: Engine) -> Iterator[Session]:
    """A session inside a transaction that is rolled back after the test."""
    with db_engine.connect() as conn:
        outer = conn.begin()
        session = Session(bind=conn, join_transaction_mode="create_savepoint")
        try:
            yield session
        finally:
            session.close()
            outer.rollback()


@pytest.fixture
def client(db: Session, reader: FakeReader) -> Iterator[TestClient]:
    """API client whose requests use the test session. HTTPS so the Secure cookie is sent."""
    from gate_api.db import get_db
    from gate_api.main import app
    from gate_api.services.recognition import Engine

    app.dependency_overrides[get_db] = lambda: db
    app.state.engine = Engine(reader)
    try:
        with TestClient(app, base_url="https://testserver") as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(get_db, None)
        app.state.engine = None


@pytest.fixture
def reader() -> FakeReader:
    """The fake recogniser used by the ``client`` fixture; set ``reader.result`` in a test."""
    return FakeReader(plate_read())


@pytest.fixture
def make_user(db: Session) -> Callable[..., "User"]:
    from gate_api.services.users import create_user

    def _make(username: str = "guard1", role: str = "guard", password: str = PASSWORD):
        user = create_user(db, username=username, password=password, role=role)
        db.flush()
        return user

    return _make


@pytest.fixture
def admin_client(client: TestClient, make_user) -> TestClient:
    make_user("admin1", "admin")
    login(client, "admin1")
    return client


@pytest.fixture
def guard_client(client: TestClient, make_user) -> TestClient:
    make_user("guard1", "guard")
    login(client, "guard1")
    return client


@pytest.fixture(autouse=True)
def media_dir(tmp_path, monkeypatch) -> Path:
    """Each test stores images in its own temporary folder."""
    from gate_api.config import settings

    path = tmp_path / "media"
    monkeypatch.setattr(settings, "media_dir", str(path))
    return path


WORKER_TOKEN = "test-worker-token-0123456789abcdef"


@pytest.fixture(autouse=True)
def test_settings(monkeypatch) -> None:
    """No background jobs in tests (they use their own DB sessions); a known worker token."""
    from gate_api.config import settings

    monkeypatch.setattr(settings, "background_jobs", False)
    monkeypatch.setattr(settings, "worker_token", WORKER_TOKEN)
    from gate_api.services.ratelimit import login_limiter

    login_limiter.clear()


@pytest.fixture
def worker_client(client: TestClient) -> TestClient:
    client.headers["Authorization"] = f"Bearer {WORKER_TOKEN}"
    return client
