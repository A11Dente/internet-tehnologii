"""Живость сервиса и журнал API: WARNING, ERROR, CRITICAL."""

from __future__ import annotations

import io
import json
import logging
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.deps import get_db
from app.logging_config import configure_logging
from app.main import create_app


def test_health_ok(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "up"}
    assert response.headers["X-Request-Id"]


def test_health_returns_503_when_database_fails(
    client: TestClient,
    caplog: pytest.LogCaptureFixture,
) -> None:
    def broken() -> Iterator[object]:
        class Dummy:
            def execute(self, *_args: object, **_kwargs: object) -> None:
                raise RuntimeError("db down")

            def close(self) -> None:
                return None

        yield Dummy()

    client.app.dependency_overrides[get_db] = broken
    caplog.set_level(logging.CRITICAL, logger="taskflow.health")
    response = client.get("/health")
    assert response.status_code == 503
    assert response.json()["database"] == "unavailable"
    assert any(record.levelno == logging.CRITICAL for record in caplog.records)
    client.app.dependency_overrides.clear()


def test_validation_is_warning_and_crash_is_error(
    client: TestClient,
    caplog: pytest.LogCaptureFixture,
) -> None:
    def boom() -> None:
        raise RuntimeError("сломалось")

    client.app.add_api_route("/__boom", boom, methods=["GET"])
    caplog.set_level(logging.WARNING, logger="taskflow")
    invalid = client.post("/api/v1/users", json={})
    assert invalid.status_code == 422
    # TestClient по умолчанию пробрасывает 500. Здесь нужен сам ответ.
    with TestClient(client.app, raise_server_exceptions=False) as quiet:
        crashed = quiet.get("/__boom")
    assert crashed.status_code == 500
    assert crashed.json()["code"] == "error"
    levels = {record.levelno for record in caplog.records}
    assert logging.WARNING in levels
    assert logging.ERROR in levels


def test_api_json_log_file(tmp_path: Path) -> None:
    path = tmp_path / "api.log"
    settings = Settings(
        database_url="sqlite://",
        log_level="INFO",
        log_format="json",
        log_file=str(path),
    )
    configure_logging(settings)
    logging.getLogger("taskflow").info("сервис поднялся")
    for handler in logging.getLogger("taskflow").handlers:
        handler.flush()
    payload = json.loads(path.read_text(encoding="utf-8").strip().splitlines()[-1])
    assert payload["level"] == "INFO"
    assert payload["message"] == "сервис поднялся"


def test_startup_logs_critical_when_database_is_down(caplog: pytest.LogCaptureFixture) -> None:
    settings = Settings(
        database_url="postgresql+psycopg://taskflow:wrong@127.0.0.1:1/taskflow",
        log_level="INFO",
        log_format="text",
        log_file=None,
    )
    application = create_app(settings)
    caplog.set_level(logging.CRITICAL, logger="taskflow")
    with TestClient(application):
        pass
    assert any(
        record.levelno == logging.CRITICAL and "недоступна" in record.message
        for record in caplog.records
    )
    application.state.engine.dispose()


def test_settings_reject_unknown_level() -> None:
    with pytest.raises(ValueError):
        Settings(log_level="verbose", log_format="text")


def test_debug_line_reaches_stream() -> None:
    buffer = io.StringIO()
    configure_logging(
        Settings(log_level="DEBUG", log_format="text", log_file=None, database_url="sqlite://"),
        stream=buffer,
    )
    logging.getLogger("taskflow.http").debug("входящий запрос")
    assert "входящий запрос" in buffer.getvalue()
