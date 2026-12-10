"""Движок SQLAlchemy. Для SQLite внешние ключи включаются на каждом соединении."""

from __future__ import annotations

from typing import Any

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Общий реестр таблиц TaskFlow."""


def make_engine(url: str) -> Engine:
    """Собрать движок. К базе на этом шаге ещё не подключаемся."""

    connect_args: dict[str, Any] = {}
    if url.startswith("sqlite"):
        connect_args["check_same_thread"] = False
    elif url.startswith("postgresql"):
        connect_args["connect_timeout"] = 3
    engine = create_engine(
        url,
        connect_args=connect_args,
        pool_pre_ping=not url.startswith("sqlite"),
    )
    if url.startswith("sqlite"):
        _force_sqlite_foreign_keys(engine)
    return engine


def _unicode_lower(value: object) -> object:
    """SQLite lower() не трогает кириллицу, поэтому поиск зовёт эту функцию."""

    if isinstance(value, str):
        return value.lower()
    return value


def _force_sqlite_foreign_keys(engine: Engine) -> None:
    @event.listens_for(engine, "connect")
    def _pragma(dbapi_connection: Any, _record: Any) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()
        dbapi_connection.create_function("py_lower", 1, _unicode_lower)
