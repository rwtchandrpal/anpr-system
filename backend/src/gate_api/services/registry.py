"""Registered-vehicle lookups used by the decision rule."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from gate_api.models import RegisteredVehicle


class DbRegistry:
    """Exact lookup on the normalised plate only (architecture D5): no fuzzy matching here."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def get_exact(self, plate: str) -> RegisteredVehicle | None:
        return self._db.scalar(select(RegisteredVehicle).where(RegisteredVehicle.plate == plate))
