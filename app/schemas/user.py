"""Схемы участника: создание, частичное обновление и чтение."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.domain import UserRole


class UserCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    email: EmailStr
    full_name: str = Field(min_length=1, max_length=120)
    role: UserRole = UserRole.MEMBER

    @field_validator("email")
    @classmethod
    def _email(cls, value: EmailStr) -> str:
        return str(value).lower()


class UserUpdate(BaseModel):
    """Все поля необязательны: в PATCH попадают только присланные."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    email: EmailStr | None = None
    full_name: str | None = Field(default=None, min_length=1, max_length=120)
    role: UserRole | None = None

    @field_validator("email")
    @classmethod
    def _email(cls, value: EmailStr | None) -> str | None:
        if value is None:
            return None
        return str(value).lower()


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    full_name: str
    role: UserRole
    created_at: datetime
    updated_at: datetime
