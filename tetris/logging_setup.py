"""Журнал Тетриса включается переменными окружения, без правки кода.

LOG_LEVEL
    DEBUG, INFO, WARNING, ERROR или CRITICAL. Регистр не важен.
LOG_FORMAT
    text — обычная строка, json — одна JSON-запись на событие.
LOG_FILE
    Необязательный путь. Пустое значение оставляет только консоль.

Пример: ``LOG_LEVEL=DEBUG LOG_FORMAT=json python -m tetris``.
"""

from __future__ import annotations

import json
import logging
import os
import sys
from datetime import UTC, datetime
from typing import TextIO

VALID_LEVELS: tuple[str, ...] = ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL")
VALID_FORMATS: tuple[str, ...] = ("text", "json")
_OWNED: set[int] = set()


class JsonLineFormatter(logging.Formatter):
    """Одна строка JSON. Кириллица не экранируется, чтобы журнал читался глазами."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, object] = {
            "ts": datetime.fromtimestamp(record.created, tz=UTC).strftime("%Y-%m-%dT%H:%M:%S"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if record.exc_info:
            payload["error"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False)


def configure_logging(
    level: str | None = None,
    fmt: str | None = None,
    file: str | None = None,
    stream: TextIO | None = None,
    *,
    read_file_env: bool = True,
) -> None:
    """Перенастроить журнал процесса. Повторный вызов заменяет только свои обработчики."""

    chosen_level = _clean(level if level is not None else os.getenv("LOG_LEVEL", "INFO")).upper()
    chosen_fmt = _clean(fmt if fmt is not None else os.getenv("LOG_FORMAT", "text")).lower()
    file_raw = _clean(os.getenv("LOG_FILE")) if read_file_env and file is None else _clean(file)

    if chosen_level not in VALID_LEVELS:
        _complain(
            "недопустимое значение LOG_LEVEL=%s, ожидается %s",
            chosen_level,
            ", ".join(VALID_LEVELS),
        )
        raise ValueError(f"недопустимый LOG_LEVEL: {chosen_level}")
    if chosen_fmt not in VALID_FORMATS:
        _complain(
            "недопустимое значение LOG_FORMAT=%s, ожидается text или json",
            chosen_fmt,
        )
        raise ValueError(f"недопустимый LOG_FORMAT: {chosen_fmt}")

    formatter: logging.Formatter
    if chosen_fmt == "json":
        formatter = JsonLineFormatter()
    else:
        formatter = logging.Formatter(
            "%(asctime)s %(levelname)s %(name)s: %(message)s",
            datefmt="%H:%M:%S",
        )

    log = logging.getLogger("tetris")
    _drop_owned(log)
    log.setLevel(getattr(logging, chosen_level))
    log.propagate = True

    console = logging.StreamHandler(stream if stream is not None else sys.stderr)
    console.setFormatter(formatter)
    _attach(log, console)

    if file_raw:
        try:
            file_handler: logging.Handler = logging.FileHandler(file_raw, encoding="utf-8")
        except OSError as exc:
            _complain("не удалось открыть LOG_FILE=%s: %s", file_raw, exc)
            raise
        file_handler.setFormatter(formatter)
        _attach(log, file_handler)

    log.debug("журнал настроен: уровень %s, формат %s", chosen_level, chosen_fmt)


def _clean(value: str | None) -> str:
    if value is None:
        return ""
    return value.strip()


def _complain(message: str, *args: object) -> None:
    """Сообщение об ошибке настройки должно пройти даже при высоком пороге."""

    log = logging.getLogger("tetris.config")
    log.setLevel(logging.ERROR)
    log.error(message, *args)


def _drop_owned(log: logging.Logger) -> None:
    kept: list[logging.Handler] = []
    for handler in log.handlers:
        if id(handler) in _OWNED:
            handler.close()
            continue
        kept.append(handler)
    log.handlers = kept
    _OWNED.clear()


def _attach(log: logging.Logger, handler: logging.Handler) -> None:
    log.addHandler(handler)
    _OWNED.add(id(handler))
