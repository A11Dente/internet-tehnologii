"""Схемы метки. Цвет хранится как #RRGGBB."""

from __future__ import annotations

import re
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

_COLOR = re.compile(r"^#[0-9A-Fa-f]{6}$")


def _color(value: str) -> str:
    if not _COLOR.match(value):
        raise ValueError("цвет нужен в виде #RRGGBB")
    return value.upper()


class LabelCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=40)
    color: str = "#4F46E5"

    @field_validator("color")
    @classmethod
    def _check_color(cls, value: str) -> str:
        return _color(value)


class LabelUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str | None = Field(default=None, min_length=1, max_length=40)
    color: str | None = None

    @field_validator("color")
    @classmethod
    def _check_color(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _color(value)


class LabelRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    color: str
    created_at: datetime
    updated_at: datetime
