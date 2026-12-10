"""Операции с участниками."""

from __future__ import annotations

import logging

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.domain import UserRole
from app.models import User
from app.schemas.user import UserCreate, UserUpdate
from app.services.support import assign_fields, folded, require, save, slice_page

logger = logging.getLogger("taskflow.users")


def create_user(session: Session, data: UserCreate) -> User:
    user = User(email=str(data.email), full_name=data.full_name, role=data.role)
    session.add(user)
    save(session)
    logger.info("создан пользователь id=%s email=%s", user.id, user.email)
    return user


def get_user(session: Session, user_id: int) -> User:
    return require(session, User, user_id, "Пользователь не найден")


def list_users(
    session: Session,
    *,
    page: int,
    page_size: int,
    role: UserRole | None,
    q: str | None,
) -> tuple[list[User], int]:
    stmt = select(User).order_by(User.id.desc())
    if role is not None:
        stmt = stmt.where(User.role == role)
    if q:
        like = f"%{q.lower()}%"
        stmt = stmt.where(
            or_(folded(session, User.full_name).like(like), folded(session, User.email).like(like))
        )
    logger.debug("список пользователей role=%s q=%s page=%s", role, q, page)
    return slice_page(session, stmt, page, page_size)


def update_user(session: Session, user_id: int, data: UserUpdate) -> User:
    user = get_user(session, user_id)
    changes = data.model_dump(exclude_unset=True)
    if "email" in changes and changes["email"] is not None:
        changes["email"] = str(changes["email"])
    assign_fields(user, changes)
    save(session)
    logger.info("обновлён пользователь id=%s", user.id)
    return user


def delete_user(session: Session, user_id: int) -> None:
    user = get_user(session, user_id)
    session.delete(user)
    save(session)
    logger.info("удалён пользователь id=%s", user_id)
