"""Общие схемы списков."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class Page[T](BaseModel):
    """Страница результата: элементы и сколько их всего без учёта среза."""

    model_config = ConfigDict(extra="ignore")

    items: list[T]
    page: int
    page_size: int
    total: int
