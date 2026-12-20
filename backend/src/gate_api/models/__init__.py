"""SQLAlchemy ORM models (architecture §7.2). Import from here so all tables are registered."""

from gate_api.models.audit import AuditLog
from gate_api.models.base import Base
from gate_api.models.cameras import Camera
from gate_api.models.entries import Entry, VisitPurpose
from gate_api.models.settings import SettingRow
from gate_api.models.users import User, UserSession
from gate_api.models.vehicles import RegisteredVehicle

__all__ = [
    "AuditLog",
    "Base",
    "Camera",
    "Entry",
    "RegisteredVehicle",
    "SettingRow",
    "User",
    "UserSession",
    "VisitPurpose",
]
