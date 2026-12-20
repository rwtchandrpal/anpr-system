from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException, Request, Response, status
from sqlalchemy import select

from gate_api import security
from gate_api.config import settings
from gate_api.models import User
from gate_api.schemas.users import LoginIn, UserOut
from gate_api.security import DB, CurrentUser
from gate_api.services import audit
from gate_api.services.ratelimit import login_limiter

router = APIRouter(prefix="/auth", tags=["auth"])


def _set_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        security.COOKIE_NAME,
        token,
        max_age=settings.session_max_days * 24 * 3600,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="strict",
        path="/",
    )


@router.post("/login")
def login(body: LoginIn, request: Request, response: Response, db: DB) -> UserOut:
    ip = security.client_ip(request)
    username = body.username.strip().lower()
    wait = login_limiter.retry_after(username, ip or "")
    if wait:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            f"Too many failed logins. Try again in {(wait + 59) // 60} min.",
            headers={"Retry-After": str(wait)},
        )
    user = db.scalar(select(User).where(User.username == username))
    if user is None:
        security.burn_password_check(body.password)
        ok = False
    else:
        ok = security.verify_password(user.password_hash, body.password) and user.is_active
    if not ok or user is None:
        audit.record(
            db,
            "login_failed",
            user_id=user.id if user else None,
            entity="user",
            after={"username": body.username[:64]},
            ip=ip,
        )
        db.commit()
        login_limiter.failed(username, ip or "")
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Wrong username or password")

    login_limiter.succeeded(username, ip or "")
    user.last_login_at = datetime.now(UTC)
    token = security.create_session(db, user, ip, request.headers.get("user-agent"))
    audit.record(db, "login", user_id=user.id, entity="user", entity_id=user.id, ip=ip)
    db.commit()
    _set_cookie(response, token)
    return UserOut.model_validate(user)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(request: Request, response: Response, db: DB, user: CurrentUser) -> None:
    token = request.cookies.get(security.COOKIE_NAME)
    if token:
        security.end_session(db, token)
        audit.record(
            db,
            "logout",
            user_id=user.id,
            entity="user",
            entity_id=user.id,
            ip=security.client_ip(request),
        )
        db.commit()
    response.delete_cookie(security.COOKIE_NAME, path="/")


@router.get("/me")
def me(user: CurrentUser) -> UserOut:
    return UserOut.model_validate(user)
