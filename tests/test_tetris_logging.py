"""Журнал Тетриса: все пять уровней, json-файл и отказ кривой настройки."""

from __future__ import annotations

import io
import json
import logging
from pathlib import Path

import pytest

from tetris.__main__ import main
from tetris.logging_setup import VALID_LEVELS, configure_logging
from tetris.session import GameSession
from tetris.tetromino import Falling
from tetris.view import frame_lines


@pytest.mark.parametrize("level", VALID_LEVELS)
def test_each_level_is_accepted(level: str) -> None:
    configure_logging(level=level, fmt="text", stream=io.StringIO(), read_file_env=False)
    assert logging.getLogger("tetris").level == getattr(logging, level)


def test_warning_hides_debug_lines() -> None:
    buffer = io.StringIO()
    configure_logging(level="WARNING", fmt="text", stream=buffer, read_file_env=False)
    logging.getLogger("tetris.session").debug("скрыто")
    logging.getLogger("tetris.session").warning("видно")
    text = buffer.getvalue()
    assert "скрыто" not in text
    assert "видно" in text


def test_gameplay_uses_every_severity() -> None:
    buffer = io.StringIO()
    configure_logging(level="DEBUG", fmt="text", stream=buffer, read_file_env=False)
    session = GameSession(seed=1, width=4, height=8)
    session.piece = Falling("O", 0, 0, 0)
    assert session.shift(-1) is False
    with pytest.raises(ValueError):
        session.shift(3)
    session.piece = Falling("I", 0, 0, 7)
    session.lines = 9
    session.tick()
    with pytest.raises(ValueError):
        GameSession(width=2, height=8)
    text = buffer.getvalue()
    assert "DEBUG" in text
    assert "INFO" in text
    assert "WARNING" in text
    assert "ERROR" in text
    assert "CRITICAL" in text
    assert "новый уровень" in text


def test_json_file_keeps_cyrillic(tmp_path: Path) -> None:
    path = tmp_path / "game.log"
    configure_logging(level="INFO", fmt="json", file=str(path), read_file_env=False)
    logging.getLogger("tetris").info("линия очищена")
    for handler in logging.getLogger("tetris").handlers:
        handler.flush()
    payload = json.loads(path.read_text(encoding="utf-8").strip().splitlines()[-1])
    assert payload["level"] == "INFO"
    assert payload["logger"] == "tetris"
    assert payload["message"] == "линия очищена"


def test_bad_level_and_format_are_errors(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.ERROR, logger="tetris.config")
    with pytest.raises(ValueError, match="LOG_LEVEL"):
        configure_logging(level="verbose", read_file_env=False)
    with pytest.raises(ValueError, match="LOG_FORMAT"):
        configure_logging(level="INFO", fmt="yaml", read_file_env=False)
    messages = " ".join(record.message for record in caplog.records)
    assert "LOG_LEVEL" in messages
    assert "LOG_FORMAT" in messages


def test_missing_log_directory_is_an_error(tmp_path: Path) -> None:
    missing = tmp_path / "нет" / "игры.log"
    with pytest.raises(OSError):
        configure_logging(level="ERROR", fmt="text", file=str(missing), read_file_env=False)


def test_broken_frame_is_logged(caplog: pytest.LogCaptureFixture) -> None:
    configure_logging(level="ERROR", fmt="text", stream=io.StringIO(), read_file_env=False)
    caplog.set_level(logging.ERROR, logger="tetris.view")
    view = {
        "width": 1,
        "height": 1,
        "cells": [["?"]],
        "score": 0,
        "lines": 0,
        "level": 1,
        "next": None,
        "active": None,
        "over": False,
    }
    with pytest.raises(KeyError):
        frame_lines(view)  # type: ignore[arg-type]
    assert any(record.levelno == logging.ERROR for record in caplog.records)


def test_preview_prints_a_frame(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("LOG_LEVEL", "INFO")
    monkeypatch.setenv("LOG_FORMAT", "text")
    monkeypatch.delenv("LOG_FILE", raising=False)
    assert main(["--preview", "--seed", "4"]) == 0
    output = capsys.readouterr().out
    assert "счёт" in output
    assert "дальше:" in output


def test_preview_rejects_bad_config(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LOG_LEVEL", "VERBOSE")
    monkeypatch.setenv("LOG_FORMAT", "text")
    monkeypatch.delenv("LOG_FILE", raising=False)
    assert main(["--preview"]) == 2
