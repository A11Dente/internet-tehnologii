"""Перечисления, общие для схем и таблиц."""

from __future__ import annotations

from enum import Enum


class UserRole(str, Enum):
    """Роль участника. На удаление влияют не роли, а внешние ключи."""

    MEMBER = "member"
    LEAD = "lead"
    GUEST = "guest"


class TaskStatus(str, Enum):
    """Состояние задачи на доске проекта."""

    BACKLOG = "backlog"
    ACTIVE = "active"
    BLOCKED = "blocked"
    DONE = "done"


class TaskPriority(str, Enum):
    """Срочность. На связи между таблицами не влияет."""

    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"
