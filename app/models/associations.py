"""Связь задач и меток. Обе стороны удаляются каскадом: пропадает только сама связь."""

from __future__ import annotations

from sqlalchemy import Column, ForeignKey, Integer, Table

from app.database import Base

task_labels = Table(
    "task_labels",
    Base.metadata,
    Column("task_id", Integer, ForeignKey("tasks.id", ondelete="CASCADE"), primary_key=True),
    Column("label_id", Integer, ForeignKey("labels.id", ondelete="CASCADE"), primary_key=True),
)
