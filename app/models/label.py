"""Метка. Удаление метки снимает её с задач и не трогает сами задачи."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.associations import task_labels
from app.models.mixins import TimeMixin

if TYPE_CHECKING:
    from app.models.task import Task


class Label(Base, TimeMixin):
    __tablename__ = "labels"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    color: Mapped[str] = mapped_column(String(7), default="#4F46E5")

    tasks: Mapped[list[Task]] = relationship(
        secondary=task_labels,
        back_populates="labels",
        passive_deletes=True,
    )
