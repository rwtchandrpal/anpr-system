from fastapi.testclient import TestClient

from gate_api.main import app
from gate_api.services.recognition import Engine


def test_health_reports_models_and_db(client: TestClient):
    body = client.get("/api/health").json()
    assert body["models"] == {"loaded": True, "version": "det-test+ocr-test", "error": None}
    assert "db" in body


def test_health_degraded_without_models():
    app.state.engine = Engine(None, "FileNotFoundError: manifest.json")
    try:
        with TestClient(app) as client:
            body = client.get("/api/health").json()
    finally:
        app.state.engine = None
    assert body["status"] == "degraded"
    assert body["models"]["loaded"] is False
    assert "manifest" in body["models"]["error"]
