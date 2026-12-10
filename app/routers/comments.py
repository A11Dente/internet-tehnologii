"""CRUD комментариев."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.deps import get_db, page_query
from app.schemas.comment import CommentCreate, CommentRead, CommentUpdate
from app.schemas.common import Page
from app.services import comments as comment_service

router = APIRouter(prefix="/comments", tags=["comments"])


@router.post("", response_model=CommentRead, status_code=201)
def create_comment(payload: CommentCreate, session: Session = Depends(get_db)) -> CommentRead:
    return CommentRead.model_validate(comment_service.create_comment(session, payload))


@router.get("", response_model=Page[CommentRead])
def list_comments(
    session: Session = Depends(get_db),
    pager: tuple[int, int] = Depends(page_query),
    task_id: int | None = Query(default=None, ge=1),
    author_id: int | None = Query(default=None, ge=1),
) -> Page[CommentRead]:
    page, page_size = pager
    rows, total = comment_service.list_comments(
        session,
        page=page,
        page_size=page_size,
        task_id=task_id,
        author_id=author_id,
    )
    return Page(
        items=[CommentRead.model_validate(row) for row in rows],
        page=page,
        page_size=page_size,
        total=total,
    )


@router.get("/{comment_id}", response_model=CommentRead)
def get_comment(comment_id: int, session: Session = Depends(get_db)) -> CommentRead:
    return CommentRead.model_validate(comment_service.get_comment(session, comment_id))


@router.patch("/{comment_id}", response_model=CommentRead)
def update_comment(
    comment_id: int,
    payload: CommentUpdate,
    session: Session = Depends(get_db),
) -> CommentRead:
    return CommentRead.model_validate(comment_service.update_comment(session, comment_id, payload))


@router.delete("/{comment_id}", status_code=204, response_class=Response)
def delete_comment(comment_id: int, session: Session = Depends(get_db)) -> Response:
    comment_service.delete_comment(session, comment_id)
    return Response(status_code=204)
