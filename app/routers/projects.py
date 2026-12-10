"""CRUD проектов."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.deps import get_db, page_query
from app.schemas.common import Page
from app.schemas.project import ProjectCreate, ProjectRead, ProjectUpdate
from app.services import projects as project_service

router = APIRouter(prefix="/projects", tags=["projects"])


@router.post("", response_model=ProjectRead, status_code=201)
def create_project(payload: ProjectCreate, session: Session = Depends(get_db)) -> ProjectRead:
    return ProjectRead.model_validate(project_service.create_project(session, payload))


@router.get("", response_model=Page[ProjectRead])
def list_projects(
    session: Session = Depends(get_db),
    pager: tuple[int, int] = Depends(page_query),
    owner_id: int | None = Query(default=None, ge=1),
    q: str | None = Query(default=None, max_length=120),
) -> Page[ProjectRead]:
    page, page_size = pager
    rows, total = project_service.list_projects(
        session, page=page, page_size=page_size, owner_id=owner_id, q=q
    )
    return Page(
        items=[ProjectRead.model_validate(row) for row in rows],
        page=page,
        page_size=page_size,
        total=total,
    )


@router.get("/{project_id}", response_model=ProjectRead)
def get_project(project_id: int, session: Session = Depends(get_db)) -> ProjectRead:
    return ProjectRead.model_validate(project_service.get_project(session, project_id))


@router.patch("/{project_id}", response_model=ProjectRead)
def update_project(
    project_id: int,
    payload: ProjectUpdate,
    session: Session = Depends(get_db),
) -> ProjectRead:
    return ProjectRead.model_validate(project_service.update_project(session, project_id, payload))


@router.delete("/{project_id}", status_code=204, response_class=Response)
def delete_project(project_id: int, session: Session = Depends(get_db)) -> Response:
    project_service.delete_project(session, project_id)
    return Response(status_code=204)
