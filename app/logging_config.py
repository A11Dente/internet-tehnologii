"""Журнал API. Уровни и формат те же, что у Тетриса: LOG_LEVEL, LOG_FORMAT, LOG_FILE.

Обработчики висят на логгере ``taskflow`` и не затирают журнал пакета ``tetris``.
"""

from __future__ import annotations

import json
import logging
import sys
from datetime import UTC, datetime
from typing import TextIO

from app.config import Settings

_OWNED: set[int] = set()


class JsonLineFormatter(logging.Formatter):
    """Строка JSON для сборщиков логов. Текст сообщения остаётся читаемым."""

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


def configure_logging(settings: Settings, stream: TextIO | None = None) -> None:
    """Включить журнал по уже проверенным настройкам."""

    log = logging.getLogger("taskflow")
    _drop_owned(log)
    log.setLevel(getattr(logging, settings.log_level))
    log.propagate = True

    if settings.log_format == "json":
        formatter: logging.Formatter = JsonLineFormatter()
    else:
        formatter = logging.Formatter(
            "%(asctime)s %(levelname)s %(name)s: %(message)s",
            datefmt="%H:%M:%S",
        )

    console = logging.StreamHandler(stream if stream is not None else sys.stderr)
    console.setFormatter(formatter)
    _attach(log, console)

    if settings.log_file:
        try:
            file_handler: logging.Handler = logging.FileHandler(settings.log_file, encoding="utf-8")
        except OSError:
            log.error("не удалось открыть LOG_FILE=%s", settings.log_file, exc_info=True)
            raise
        file_handler.setFormatter(formatter)
        _attach(log, file_handler)

    log.debug("журнал API: уровень %s, формат %s", settings.log_level, settings.log_format)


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
