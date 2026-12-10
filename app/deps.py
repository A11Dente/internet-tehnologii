"""Зависимости маршрутов."""

from __future__ import annotations

from collections.abc import Iterator

from fastapi import Query, Request
from sqlalchemy.orm import Session


def get_db(request: Request) -> Iterator[Session]:
    """Сессия на один запрос. Закрывается даже если обработчик бросил ошибку."""

    factory = request.app.state.session_factory
    session = factory()
    try:
        yield session
    finally:
        session.close()


def page_query(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
) -> tuple[int, int]:
    """Общие параметры страницы для списков."""

    return page, page_size
