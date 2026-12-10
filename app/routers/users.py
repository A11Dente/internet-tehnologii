"""CRUD участников."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.deps import get_db, page_query
from app.domain import UserRole
from app.schemas.common import Page
from app.schemas.user import UserCreate, UserRead, UserUpdate
from app.services import users as user_service

router = APIRouter(prefix="/users", tags=["users"])


@router.post("", response_model=UserRead, status_code=201)
def create_user(payload: UserCreate, session: Session = Depends(get_db)) -> UserRead:
    return UserRead.model_validate(user_service.create_user(session, payload))


@router.get("", response_model=Page[UserRead])
def list_users(
    session: Session = Depends(get_db),
    pager: tuple[int, int] = Depends(page_query),
    role: UserRole | None = None,
    q: str | None = Query(default=None, max_length=120),
) -> Page[UserRead]:
    page, page_size = pager
    rows, total = user_service.list_users(session, page=page, page_size=page_size, role=role, q=q)
    return Page(
        items=[UserRead.model_validate(row) for row in rows],
        page=page,
        page_size=page_size,
        total=total,
    )


@router.get("/{user_id}", response_model=UserRead)
def get_user(user_id: int, session: Session = Depends(get_db)) -> UserRead:
    return UserRead.model_validate(user_service.get_user(session, user_id))


@router.patch("/{user_id}", response_model=UserRead)
def update_user(
    user_id: int,
    payload: UserUpdate,
    session: Session = Depends(get_db),
) -> UserRead:
    return UserRead.model_validate(user_service.update_user(session, user_id, payload))


@router.delete("/{user_id}", status_code=204, response_class=Response)
def delete_user(user_id: int, session: Session = Depends(get_db)) -> Response:
    user_service.delete_user(session, user_id)
    return Response(status_code=204)
