"""Операции с проектами."""

from __future__ import annotations

import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Project, User
from app.schemas.project import ProjectCreate, ProjectUpdate
from app.services.support import assign_fields, folded, require, save, slice_page

logger = logging.getLogger("taskflow.projects")


def create_project(session: Session, data: ProjectCreate) -> Project:
    require(session, User, data.owner_id, "Владелец не найден")
    project = Project(name=data.name, description=data.description, owner_id=data.owner_id)
    session.add(project)
    save(session)
    logger.info("создан проект id=%s owner=%s", project.id, project.owner_id)
    return project


def get_project(session: Session, project_id: int) -> Project:
    return require(session, Project, project_id, "Проект не найден")


def list_projects(
    session: Session,
    *,
    page: int,
    page_size: int,
    owner_id: int | None,
    q: str | None,
) -> tuple[list[Project], int]:
    stmt = select(Project).order_by(Project.id.desc())
    if owner_id is not None:
        stmt = stmt.where(Project.owner_id == owner_id)
    if q:
        stmt = stmt.where(folded(session, Project.name).like(f"%{q.lower()}%"))
    logger.debug("список проектов owner=%s q=%s page=%s", owner_id, q, page)
    return slice_page(session, stmt, page, page_size)


def update_project(session: Session, project_id: int, data: ProjectUpdate) -> Project:
    project = get_project(session, project_id)
    changes = data.model_dump(exclude_unset=True)
    if "owner_id" in changes and changes["owner_id"] is not None:
        require(session, User, int(changes["owner_id"]), "Владелец не найден")
    assign_fields(project, changes, nullable={"description"})
    save(session)
    logger.info("обновлён проект id=%s", project.id)
    return project


def delete_project(session: Session, project_id: int) -> None:
    project = get_project(session, project_id)
    session.delete(project)
    save(session)
    logger.info("удалён проект id=%s", project_id)
