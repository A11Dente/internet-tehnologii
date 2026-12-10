"""Проект. Владелец обязателен: ON DELETE RESTRICT не даст удалить пользователя."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.mixins import TimeMixin

if TYPE_CHECKING:
    from app.models.task import Task
    from app.models.user import User


class Project(Base, TimeMixin):
    __tablename__ = "projects"
    __table_args__ = (UniqueConstraint("owner_id", "name", name="uq_projects_owner_name"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    description: Mapped[str | None] = mapped_column(Text, default=None)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)

    owner: Mapped[User] = relationship(back_populates="owned_projects")
    tasks: Mapped[list[Task]] = relationship(
        back_populates="project",
        passive_deletes=True,
    )
