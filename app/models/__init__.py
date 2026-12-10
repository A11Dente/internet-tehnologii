"""Импорт всех таблиц, чтобы метаданные и связи собрались до первого запроса."""

from sqlalchemy.orm import configure_mappers

from app.models.associations import task_labels
from app.models.comment import Comment
from app.models.label import Label
from app.models.project import Project
from app.models.task import Task
from app.models.user import User

configure_mappers()

__all__ = ["Comment", "Label", "Project", "Task", "User", "task_labels"]
