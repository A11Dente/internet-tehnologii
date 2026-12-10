"""Настройки читаются из окружения и необязательного файла .env."""

from __future__ import annotations

from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_LEVELS = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
_FORMATS = {"text", "json"}


class Settings(BaseSettings):
    """Параметры процесса. Имена полей совпадают с переменными окружения."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "TaskFlow API"
    database_url: str = "postgresql+psycopg://taskflow:taskflow@localhost:5432/taskflow"
    log_level: str = "INFO"
    log_format: str = "text"
    log_file: str | None = None

    @field_validator("log_level", mode="before")
    @classmethod
    def _level(cls, value: object) -> str:
        if not isinstance(value, str):
            raise ValueError("LOG_LEVEL должен быть строкой")
        normalized = value.strip().upper()
        if normalized not in _LEVELS:
            raise ValueError("LOG_LEVEL: DEBUG, INFO, WARNING, ERROR или CRITICAL")
        return normalized

    @field_validator("log_format", mode="before")
    @classmethod
    def _format(cls, value: object) -> str:
        if not isinstance(value, str):
            raise ValueError("LOG_FORMAT должен быть строкой")
        normalized = value.strip().lower()
        if normalized not in _FORMATS:
            raise ValueError("LOG_FORMAT: text или json")
        return normalized

    @field_validator("log_file", mode="before")
    @classmethod
    def _file(cls, value: object) -> str | None:
        if value is None:
            return None
        if not isinstance(value, str):
            raise ValueError("LOG_FILE должен быть путём")
        cleaned = value.strip()
        return cleaned or None


@lru_cache
def get_settings() -> Settings:
    """Один раз на процесс. Тесты сбрасывают кэш через ``cache_clear``."""

    return Settings()
