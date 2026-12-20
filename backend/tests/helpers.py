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


def jpeg(width: int = 120, height: int = 80) -> bytes:
    """A tiny synthetic JPEG (no real plate or person)."""
    import cv2
    import numpy as np

    ok, data = cv2.imencode(".jpg", np.full((height, width, 3), 128, dtype=np.uint8))
    assert ok
    return data.tobytes()


def plate_read(text: str = "MH12AB1234", confidence: float = 0.95, valid: bool | None = None):
    """A PlateRead as the pipeline would return it."""
    import numpy as np

    from anpr_core.grammar import normalize, validate
    from anpr_core.types import PlateBox, PlateRead

    normalized = normalize(text)
    fmt = validate(normalized)
    return PlateRead(
        raw_text=text,
        normalized=normalized,
        corrected=None,
        corrections=[],
        plate_format=fmt.plate_format,
        format_valid=fmt.format_valid if valid is None else valid,
        confidence=confidence,
        char_confidences=[confidence] * len(normalized),
        box=PlateBox((0, 0, 40, 20), 0.9),
        crop=np.zeros((20, 60, 3), dtype=np.uint8),
        frames_used=1,
        model_version="det-test+ocr-test",
        latency_ms={"detect": 1.0, "ocr": 2.0},
    )


class FakeReader:
    """Stands in for the pipeline. ``result`` may be a PlateRead, None or an exception."""

    model_version = "det-test+ocr-test"

    def __init__(self, result=None):
        self.result = result

    def read_plate(self, image):
        if isinstance(self.result, Exception):
            raise self.result
        return self.result


def api_routes(app) -> list:
    """Every HTTP route as (methods, path, dependant).

    FastAPI 0.16x keeps included routers as ``_IncludedRouter`` objects in ``app.routes``, so
    walking ``app.routes`` for ``APIRoute`` alone silently finds nothing.
    """
    from fastapi.routing import APIRoute

    found = []
    for route in app.routes:
        if isinstance(route, APIRoute):
            found.append((route.methods, route.path, route.dependant))
        contexts = getattr(route, "effective_route_contexts", None)
        if contexts is not None:
            for ctx in contexts() if callable(contexts) else contexts:
                if ctx.methods:
                    found.append((ctx.methods, ctx.path, ctx.dependant))
    return found
