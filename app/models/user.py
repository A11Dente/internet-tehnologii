"""Участник. Его нельзя удалить, пока он владеет проектом или написал комментарий."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.domain import UserRole
from app.models.columns import str_enum
from app.models.mixins import TimeMixin

if TYPE_CHECKING:
    from app.models.comment import Comment
    from app.models.project import Project
    from app.models.task import Task


class User(Base, TimeMixin):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(120))
    role: Mapped[UserRole] = mapped_column(
        str_enum(UserRole, "user_role"),
        default=UserRole.MEMBER,
    )

    # passive_deletes="all": базу не подменяем UPDATE-ами, пусть сработают RESTRICT и SET NULL.
    owned_projects: Mapped[list[Project]] = relationship(
        back_populates="owner",
        passive_deletes="all",
    )
    assigned_tasks: Mapped[list[Task]] = relationship(
        back_populates="assignee",
        passive_deletes="all",
    )
    comments: Mapped[list[Comment]] = relationship(
        back_populates="author",
        passive_deletes="all",
    )
