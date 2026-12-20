"""User accounts: create, update, deactivate, reset password (PRD A-9)."""

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from gate_api import security
from gate_api.models import User
from gate_api.services import audit


class UserError(ValueError):
    """A request that breaks a user-account rule. The message is safe to show."""


def _snapshot(user: User) -> dict[str, Any]:
    # Never put the password hash in the audit log.
    return {
        "username": user.username,
        "display_name": user.display_name,
        "role": user.role,
        "is_active": user.is_active,
    }


def create_user(
    db: Session,
    *,
    username: str,
    password: str,
    role: str,
    display_name: str | None = None,
    actor_id: int | None = None,
    ip: str | None = None,
) -> User:
    if db.scalar(select(User.id).where(User.username == username)) is not None:
        raise UserError("Username already exists")
    user = User(
        username=username,
        password_hash=security.hash_password(password),
        role=role,
        display_name=display_name,
    )
    db.add(user)
    db.flush()
    audit.record(
        db,
        "user.create",
        user_id=actor_id,
        entity="user",
        entity_id=user.id,
        after=_snapshot(user),
        ip=ip,
    )
    return user


def update_user(
    db: Session, user: User, changes: dict[str, Any], *, actor: User, ip: str | None = None
) -> User:
    """Apply ``changes`` (display_name, role, is_active, password). Ends sessions when needed."""
    if user.id == actor.id and (
        changes.get("is_active") is False or changes.get("role", user.role) != user.role
    ):
        raise UserError("You cannot deactivate yourself or change your own role")
    before = _snapshot(user)
    for field in ("display_name", "role", "is_active"):
        if field in changes:
            setattr(user, field, changes[field])
    password_reset = changes.get("password") is not None
    if password_reset:
        user.password_hash = security.hash_password(changes["password"])
    # A deactivated user, a changed role or a new password must log in again.
    if password_reset or not user.is_active or user.role != before["role"]:
        security.end_all_sessions(db, user.id)
    after = _snapshot(user) | ({"password_reset": True} if password_reset else {})
    audit.record(
        db,
        "user.update",
        user_id=actor.id,
        entity="user",
        entity_id=user.id,
        before=before,
        after=after,
        ip=ip,
    )
    return user
