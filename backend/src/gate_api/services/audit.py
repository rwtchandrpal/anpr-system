"""Audit log writes (architecture §10). Rows are append-only."""

from typing import Any

from sqlalchemy.orm import Session

from gate_api.models import AuditLog


def record(
    db: Session,
    action: str,
    *,
    user_id: int | None = None,
    entity: str | None = None,
    entity_id: int | str | None = None,
    before: dict[str, Any] | None = None,
    after: dict[str, Any] | None = None,
    ip: str | None = None,
) -> AuditLog:
    """Add one audit row to the session. The caller commits it with the change it describes."""
    row = AuditLog(
        user_id=user_id,
        action=action,
        entity=entity,
        entity_id=None if entity_id is None else str(entity_id),
        before=before,
        after=after,
        ip=ip,
    )
    db.add(row)
    return row
