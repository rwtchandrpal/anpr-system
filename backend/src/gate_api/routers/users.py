from fastapi import APIRouter, HTTPException, Request, status
from sqlalchemy import select

from gate_api import security
from gate_api.models import User
from gate_api.schemas.users import UserCreate, UserOut, UserUpdate
from gate_api.security import DB, AdminUser
from gate_api.services import users as user_service

router = APIRouter(prefix="/users", tags=["users"])


@router.get("")
def list_users(db: DB, _: AdminUser) -> list[UserOut]:
    users = db.scalars(select(User).order_by(User.username)).all()
    return [UserOut.model_validate(u) for u in users]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_user(body: UserCreate, request: Request, db: DB, admin: AdminUser) -> UserOut:
    try:
        user = user_service.create_user(
            db, **body.model_dump(), actor_id=admin.id, ip=security.client_ip(request)
        )
    except user_service.UserError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc
    db.commit()
    return UserOut.model_validate(user)


@router.patch("/{user_id}")
def update_user(
    user_id: int, body: UserUpdate, request: Request, db: DB, admin: AdminUser
) -> UserOut:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    changes = body.model_dump(exclude_unset=True)
    if changes.get("role") is None:
        changes.pop("role", None)
    if changes.get("is_active") is None:
        changes.pop("is_active", None)
    try:
        user_service.update_user(db, user, changes, actor=admin, ip=security.client_ip(request))
    except user_service.UserError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc
    db.commit()
    return UserOut.model_validate(user)
