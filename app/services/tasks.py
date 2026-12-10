"""Операции с задачами: фильтры, метки и необязательный исполнитель."""

from __future__ import annotations

import logging
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.domain import TaskPriority, TaskStatus
from app.errors import FlowError
from app.models import Label, Project, Task, User
from app.schemas.task import TaskCreate, TaskUpdate
from app.services.support import assign_fields, folded, require, save, slice_page

logger = logging.getLogger("taskflow.tasks")


def create_task(session: Session, data: TaskCreate) -> Task:
    require(session, Project, data.project_id, "Проект не найден")
    if data.assignee_id is not None:
        require(session, User, data.assignee_id, "Исполнитель не найден")
    task = Task(
        title=data.title,
        description=data.description,
        status=data.status,
        priority=data.priority,
        due_on=data.due_on,
        project_id=data.project_id,
        assignee_id=data.assignee_id,
    )
    task.labels = _labels(session, data.label_ids)
    session.add(task)
    save(session)
    logger.info("создана задача id=%s project=%s", task.id, task.project_id)
    return task


def get_task(session: Session, task_id: int) -> Task:
    task = session.scalar(select(Task).options(selectinload(Task.labels)).where(Task.id == task_id))
    if task is None:
        logger.warning("Задача не найдена (id=%s)", task_id)
        raise FlowError(404, "Задача не найдена", "not_found")
    return task


def list_tasks(
    session: Session,
    *,
    page: int,
    page_size: int,
    project_id: int | None,
    status: TaskStatus | None,
    priority: TaskPriority | None,
    assignee_id: int | None,
    label_id: int | None,
    q: str | None,
    due_before: date | None,
) -> tuple[list[Task], int]:
    stmt = select(Task).options(selectinload(Task.labels)).order_by(Task.id.desc())
    if project_id is not None:
        stmt = stmt.where(Task.project_id == project_id)
    if status is not None:
        stmt = stmt.where(Task.status == status)
    if priority is not None:
        stmt = stmt.where(Task.priority == priority)
    if assignee_id is not None:
        stmt = stmt.where(Task.assignee_id == assignee_id)
    if label_id is not None:
        stmt = stmt.where(Task.labels.any(Label.id == label_id))
    if q:
        stmt = stmt.where(folded(session, Task.title).like(f"%{q.lower()}%"))
    if due_before is not None:
        stmt = stmt.where(Task.due_on.is_not(None), Task.due_on <= due_before)
    logger.debug(
        "список задач project=%s status=%s priority=%s assignee=%s label=%s q=%s due_before=%s",
        project_id,
        status,
        priority,
        assignee_id,
        label_id,
        q,
        due_before,
    )
    return slice_page(session, stmt, page, page_size)


def update_task(session: Session, task_id: int, data: TaskUpdate) -> Task:
    task = get_task(session, task_id)
    changes = data.model_dump(exclude_unset=True)
    label_ids = changes.pop("label_ids", None)
    if "project_id" in changes and changes["project_id"] is not None:
        require(session, Project, int(changes["project_id"]), "Проект не найден")
    if "assignee_id" in changes and changes["assignee_id"] is not None:
        require(session, User, int(changes["assignee_id"]), "Исполнитель не найден")
    assign_fields(task, changes, nullable={"description", "due_on", "assignee_id"})
    if label_ids is not None:
        task.labels = _labels(session, list(label_ids))
    save(session)
    logger.info("обновлена задача id=%s", task.id)
    return get_task(session, task.id)


def delete_task(session: Session, task_id: int) -> None:
    task = get_task(session, task_id)
    session.delete(task)
    save(session)
    logger.info("удалена задача id=%s", task_id)


def _labels(session: Session, ids: list[int]) -> list[Label]:
    unique_ids = list(dict.fromkeys(ids))
    if not unique_ids:
        return []
    found = list(session.scalars(select(Label).where(Label.id.in_(unique_ids))).all())
    if len(found) != len(unique_ids):
        logger.warning("часть меток не найдена: %s", unique_ids)
        raise FlowError(404, "Одна или несколько меток не найдены", "not_found")
    return found
