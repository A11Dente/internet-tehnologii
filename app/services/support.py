"""Общие шаги записи: страница выборки, обязательная строка, перевод IntegrityError."""

from __future__ import annotations

import logging
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.sql import Select

from app.errors import FlowError

logger = logging.getLogger("taskflow.db")


def folded(session: Session, column: Any) -> Any:
    """Нижний регистр для фильтра. На SQLite это py_lower, на PostgreSQL — lower."""

    bind = session.get_bind()
    if bind is not None and bind.dialect.name == "sqlite":
        return func.py_lower(column)
    return func.lower(column)


def save(session: Session) -> None:
    """Зафиксировать сессию. Конфликт уникальности и RESTRICT становятся 409."""

    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raw = str(exc.orig).lower()
        logger.warning("конфликт целостности: %s", raw)
        if "unique" in raw or "duplicate" in raw:
            raise FlowError(409, "Запись с такими данными уже существует", "conflict") from exc
        raise FlowError(
            409,
            "Нельзя выполнить операцию: запись ещё используется",
            "restricted",
        ) from exc


def require[T](session: Session, model: type[T], ident: int, message: str) -> T:
    found = session.get(model, ident)
    if found is None:
        logger.warning("%s (id=%s)", message, ident)
        raise FlowError(404, message, "not_found")
    return found


def slice_page[T](
    session: Session, stmt: Select[tuple[T]], page: int, page_size: int
) -> tuple[list[T], int]:
    total = session.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = session.scalars(stmt.offset((page - 1) * page_size).limit(page_size)).unique().all()
    return list(rows), int(total)


def assign_fields(
    obj: object, changes: dict[str, object], *, nullable: set[str] | None = None
) -> None:
    """Перенести поля PATCH. null запрещён везде, кроме явно очищаемых колонок."""

    allowed = nullable or set()
    for key, value in changes.items():
        if value is None and key not in allowed:
            raise FlowError(422, f"Поле {key} нельзя обнулить", "validation")
        setattr(obj, key, value)
