"""CRUD задач с фильтрами по проекту, статусу, сроку и метке."""

from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.deps import get_db, page_query
from app.domain import TaskPriority, TaskStatus
from app.schemas.common import Page
from app.schemas.task import TaskCreate, TaskRead, TaskUpdate
from app.services import tasks as task_service

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.post("", response_model=TaskRead, status_code=201)
def create_task(payload: TaskCreate, session: Session = Depends(get_db)) -> TaskRead:
    return TaskRead.model_validate(task_service.create_task(session, payload))


@router.get("", response_model=Page[TaskRead])
def list_tasks(
    session: Session = Depends(get_db),
    pager: tuple[int, int] = Depends(page_query),
    project_id: int | None = Query(default=None, ge=1),
    status: TaskStatus | None = None,
    priority: TaskPriority | None = None,
    assignee_id: int | None = Query(default=None, ge=1),
    label_id: int | None = Query(default=None, ge=1),
    q: str | None = Query(default=None, max_length=180),
    due_before: date | None = None,
) -> Page[TaskRead]:
    page, page_size = pager
    rows, total = task_service.list_tasks(
        session,
        page=page,
        page_size=page_size,
        project_id=project_id,
        status=status,
        priority=priority,
        assignee_id=assignee_id,
        label_id=label_id,
        q=q,
        due_before=due_before,
    )
    return Page(
        items=[TaskRead.model_validate(row) for row in rows],
        page=page,
        page_size=page_size,
        total=total,
    )


@router.get("/{task_id}", response_model=TaskRead)
def get_task(task_id: int, session: Session = Depends(get_db)) -> TaskRead:
    return TaskRead.model_validate(task_service.get_task(session, task_id))


@router.patch("/{task_id}", response_model=TaskRead)
def update_task(
    task_id: int,
    payload: TaskUpdate,
    session: Session = Depends(get_db),
) -> TaskRead:
    return TaskRead.model_validate(task_service.update_task(session, task_id, payload))


@router.delete("/{task_id}", status_code=204, response_class=Response)
def delete_task(task_id: int, session: Session = Depends(get_db)) -> Response:
    task_service.delete_task(session, task_id)
    return Response(status_code=204)
