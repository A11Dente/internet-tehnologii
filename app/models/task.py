"""Задача принадлежит проекту. Исполнитель необязателен и обнуляется вместе с пользователем."""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import Date, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.domain import TaskPriority, TaskStatus
from app.models.associations import task_labels
from app.models.columns import str_enum
from app.models.mixins import TimeMixin

if TYPE_CHECKING:
    from app.models.comment import Comment
    from app.models.label import Label
    from app.models.project import Project
    from app.models.user import User


class Task(Base, TimeMixin):
    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(180))
    description: Mapped[str | None] = mapped_column(Text, default=None)
    status: Mapped[TaskStatus] = mapped_column(
        str_enum(TaskStatus, "task_status"),
        default=TaskStatus.BACKLOG,
    )
    priority: Mapped[TaskPriority] = mapped_column(
        str_enum(TaskPriority, "task_priority"),
        default=TaskPriority.NORMAL,
    )
    due_on: Mapped[date | None] = mapped_column(Date, default=None)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"),
        index=True,
    )
    assignee_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        index=True,
        default=None,
    )

    project: Mapped[Project] = relationship(back_populates="tasks")
    assignee: Mapped[User | None] = relationship(back_populates="assigned_tasks")
    labels: Mapped[list[Label]] = relationship(
        secondary=task_labels,
        back_populates="tasks",
        passive_deletes=True,
    )
    comments: Mapped[list[Comment]] = relationship(
        back_populates="task",
        passive_deletes=True,
    )
