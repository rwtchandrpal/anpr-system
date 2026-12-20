from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Role = Literal["guard", "admin"]
Username = Field(pattern=r"^[a-z0-9_.-]{3,32}$", description="Lowercase letters, digits, _ . -")
Password = Field(min_length=8, max_length=128)


class LoginIn(BaseModel):
    username: str = Field(max_length=64)
    password: str = Field(max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    display_name: str | None
    role: Role
    is_active: bool
    created_at: datetime
    last_login_at: datetime | None


class UserCreate(BaseModel):
    username: str = Username
    password: str = Password
    display_name: str | None = Field(default=None, max_length=100)
    role: Role


class UserUpdate(BaseModel):
    """Only the fields that are sent are changed."""

    display_name: str | None = Field(default=None, max_length=100)
    role: Role | None = None
    is_active: bool | None = None
    password: str | None = Field(default=None, min_length=8, max_length=128)
