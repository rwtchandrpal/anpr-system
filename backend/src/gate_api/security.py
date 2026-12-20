"""Passwords, login sessions and role checks (architecture §10).

Every API route must depend on ``current_user`` or ``require_admin`` unless it is listed in
``PUBLIC_ROUTES``; ``tests/test_access.py`` checks this (deny by default).
"""

import hashlib
import ipaddress
import secrets
from datetime import UTC, datetime, timedelta
from typing import Annotated

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from fastapi import Depends, HTTPException, Request, status
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from gate_api.config import settings
from gate_api.db import get_db
from gate_api.models import User, UserSession

COOKIE_NAME = "gate_session"
PUBLIC_ROUTES = {("GET", "/api/health"), ("POST", "/api/auth/login")}
_LAST_SEEN_STEP = timedelta(minutes=1)

_hasher = PasswordHasher()  # Argon2id with the library's recommended parameters
_DUMMY_HASH = _hasher.hash(secrets.token_hex(16))


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    try:
        return _hasher.verify(password_hash, password)
    except (VerificationError, InvalidHashError):
        return False


def burn_password_check(password: str) -> None:
    """Spend the same time as a real check, so unknown usernames are not revealed by timing."""
    verify_password(_DUMMY_HASH, password)


def _token_id(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def create_session(db: Session, user: User, ip: str | None, user_agent: str | None) -> str:
    """Store a new session and return the random token for the cookie."""
    token = secrets.token_urlsafe(32)  # 256 bits
    now = datetime.now(UTC)
    db.add(
        UserSession(
            id=_token_id(token),
            user_id=user.id,
            created_at=now,
            last_seen_at=now,
            expires_at=now + timedelta(days=settings.session_max_days),
            ip=ip,
            user_agent=(user_agent or "")[:300] or None,
        )
    )
    return token


def end_session(db: Session, token: str) -> None:
    db.execute(delete(UserSession).where(UserSession.id == _token_id(token)))


def end_all_sessions(db: Session, user_id: int) -> None:
    db.execute(delete(UserSession).where(UserSession.user_id == user_id))


def _unauthorized() -> HTTPException:
    return HTTPException(status.HTTP_401_UNAUTHORIZED, "Not logged in")


def current_user(request: Request, db: Annotated[Session, Depends(get_db)]) -> User:
    """The logged-in, active user. Raises 401 otherwise."""
    token = request.cookies.get(COOKIE_NAME)
    if not token:
        raise _unauthorized()
    row = db.execute(
        select(UserSession, User)
        .join(User, User.id == UserSession.user_id)
        .where(UserSession.id == _token_id(token))
    ).first()
    if row is None:
        raise _unauthorized()
    session, user = row
    now = datetime.now(UTC)
    idle_limit = session.last_seen_at + timedelta(hours=settings.session_idle_hours)
    if not user.is_active or now >= session.expires_at or now >= idle_limit:
        db.delete(session)
        db.commit()
        raise _unauthorized()
    if now - session.last_seen_at > _LAST_SEEN_STEP:
        session.last_seen_at = now
        db.commit()
    return user


def require_admin(user: Annotated[User, Depends(current_user)]) -> User:
    if user.role != "admin":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Admin only")
    return user


CurrentUser = Annotated[User, Depends(current_user)]
AdminUser = Annotated[User, Depends(require_admin)]
DB = Annotated[Session, Depends(get_db)]


_PLACEHOLDER_TOKENS = {"", "change-me-to-a-long-random-string"}


def require_worker(request: Request) -> None:
    """Bearer WORKER_TOKEN check for /worker/* routes only (constant-time compare)."""
    expected = settings.worker_token
    header = request.headers.get("authorization", "")
    scheme, _, token = header.partition(" ")
    if (
        expected in _PLACEHOLDER_TOKENS
        or len(expected) < 24
        or scheme.lower() != "bearer"
        or not secrets.compare_digest(token.encode(), expected.encode())
    ):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid worker token")


WorkerAuth = Depends(require_worker)


def _trusted(ip: str) -> bool:
    try:
        addr = ipaddress.ip_address(ip.strip())
    except ValueError:
        return False
    for net in settings.trusted_proxies.split(","):
        if net.strip():
            try:
                if addr in ipaddress.ip_network(net.strip(), strict=False):
                    return True
            except ValueError:
                continue
    return False


def client_ip(request: Request) -> str | None:
    """The user's address, for audit rows and the login limit.

    Behind a trusted proxy the address comes from X-Forwarded-For: the right-most entry that is
    not itself a trusted proxy (entries further left can be forged by the client).
    """
    peer = request.client.host if request.client else None
    if peer is None or not _trusted(peer):
        return peer
    hops = [h.strip() for h in request.headers.get("x-forwarded-for", "").split(",") if h.strip()]
    for hop in reversed(hops):
        if not _trusted(hop):
            try:
                return str(ipaddress.ip_address(hop))
            except ValueError:
                return peer
    return peer
