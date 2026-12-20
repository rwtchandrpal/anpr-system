"""Audit log viewer (architecture §10). Admin only; the log itself is append-only."""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from gate_api.models import AuditLog, User
from gate_api.schemas.admin import AuditOut
from gate_api.schemas.common import Page
from gate_api.security import DB, AdminUser
from gate_api.timeutil import local_day_bounds

router = APIRouter(prefix="/audit", tags=["audit"])


def audit_out(rows: list[tuple[AuditLog, str | None]]) -> list[AuditOut]:
    return [
        AuditOut(
            id=a.id,
            at=a.at,
            user_id=a.user_id,
            username=username,
            action=a.action,
            entity=a.entity,
            entity_id=a.entity_id,
            before=a.before,
            after=a.after,
            ip=a.ip,
        )
        for a, username in rows
    ]


def entity_trail(db: Session, entity: str, entity_id: int | str) -> list[AuditOut]:
    rows = db.execute(
        select(AuditLog, User.username)
        .outerjoin(User, User.id == AuditLog.user_id)
        .where(AuditLog.entity == entity, AuditLog.entity_id == str(entity_id))
        .order_by(AuditLog.id)
    ).all()
    return audit_out([tuple(r) for r in rows])


@router.get("")
def list_audit(
    db: DB,
    _: AdminUser,
    user_id: int | None = None,
    action: Annotated[str | None, Query(max_length=60, description="Action or prefix")] = None,
    entity: str | None = None,
    entity_id: str | None = None,
    date_from: Annotated[date | None, Query(alias="from")] = None,
    date_to: Annotated[date | None, Query(alias="to")] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Page[AuditOut]:
    query = select(AuditLog, User.username).outerjoin(User, User.id == AuditLog.user_id)
    if user_id is not None:
        query = query.where(AuditLog.user_id == user_id)
    if action:
        query = query.where(AuditLog.action.startswith(action, autoescape=True))
    if entity:
        query = query.where(AuditLog.entity == entity)
    if entity_id:
        query = query.where(AuditLog.entity_id == entity_id)
    if date_from:
        query = query.where(AuditLog.at >= local_day_bounds(date_from)[0])
    if date_to:
        query = query.where(AuditLog.at < local_day_bounds(date_to)[1])
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = db.execute(query.order_by(AuditLog.id.desc()).limit(limit).offset(offset)).all()
    return Page(items=audit_out([tuple(r) for r in rows]), total=total)
