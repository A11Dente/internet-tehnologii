"""Колонка-перечисление как строка, чтобы SQLite и PostgreSQL вели себя одинаково."""

from __future__ import annotations

from enum import Enum as PyEnum

from sqlalchemy import Enum


def str_enum(enum_cls: type[PyEnum], name: str) -> Enum:
    return Enum(
        enum_cls,
        name=name,
        native_enum=False,
        length=16,
        values_callable=lambda items: [item.value for item in items],
    )
