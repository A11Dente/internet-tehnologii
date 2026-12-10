"""Общий клиент API на файловом SQLite, без PostgreSQL."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.database import Base
from app.main import create_app


@pytest.fixture
def client(tmp_path: Path) -> Iterator[TestClient]:
    settings = Settings(
        app_name="TaskFlow API",
        database_url=f"sqlite:///{tmp_path / 'flow.sqlite'}",
        log_level="DEBUG",
        log_format="text",
        log_file=None,
    )
    application = create_app(settings)
    Base.metadata.create_all(application.state.engine)
    with TestClient(application) as test_client:
        yield test_client
    application.state.engine.dispose()
