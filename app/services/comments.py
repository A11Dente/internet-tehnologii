"""Операции с комментариями."""

from __future__ import annotations

import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Comment, Task, User
from app.schemas.comment import CommentCreate, CommentUpdate
from app.services.support import assign_fields, require, save, slice_page

logger = logging.getLogger("taskflow.comments")


def create_comment(session: Session, data: CommentCreate) -> Comment:
    require(session, Task, data.task_id, "Задача не найдена")
    require(session, User, data.author_id, "Автор не найден")
    comment = Comment(body=data.body, task_id=data.task_id, author_id=data.author_id)
    session.add(comment)
    save(session)
    logger.info("создан комментарий id=%s task=%s", comment.id, comment.task_id)
    return comment


def get_comment(session: Session, comment_id: int) -> Comment:
    return require(session, Comment, comment_id, "Комментарий не найден")


def list_comments(
    session: Session,
    *,
    page: int,
    page_size: int,
    task_id: int | None,
    author_id: int | None,
) -> tuple[list[Comment], int]:
    stmt = select(Comment).order_by(Comment.id.desc())
    if task_id is not None:
        stmt = stmt.where(Comment.task_id == task_id)
    if author_id is not None:
        stmt = stmt.where(Comment.author_id == author_id)
    logger.debug("список комментариев task=%s author=%s page=%s", task_id, author_id, page)
    return slice_page(session, stmt, page, page_size)


def update_comment(session: Session, comment_id: int, data: CommentUpdate) -> Comment:
    comment = get_comment(session, comment_id)
    assign_fields(comment, data.model_dump(exclude_unset=True))
    save(session)
    logger.info("обновлён комментарий id=%s", comment.id)
    return comment


def delete_comment(session: Session, comment_id: int) -> None:
    comment = get_comment(session, comment_id)
    session.delete(comment)
    save(session)
    logger.info("удалён комментарий id=%s", comment_id)
