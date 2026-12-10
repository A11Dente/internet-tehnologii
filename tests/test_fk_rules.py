"""CASCADE, SET NULL и RESTRICT так, как они заданы в моделях и в миграции."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect
from tests.toolbox import create_comment, create_label, create_project, create_task, create_user

MIGRATION = Path("alembic/versions/20251210_0001_initial.py")


def test_migration_source_mentions_all_three_actions() -> None:
    text = MIGRATION.read_text(encoding="utf-8")
    assert text.count('ondelete="CASCADE"') >= 4
    assert 'ondelete="SET NULL"' in text
    assert text.count('ondelete="RESTRICT"') >= 2


def test_restrict_set_null_and_cascade(client: TestClient) -> None:
    owner = create_user(client, email="owner@example.com", full_name="Владелец")
    author = create_user(client, email="author@example.com", full_name="Автор")
    assignee = create_user(client, email="assignee@example.com", full_name="Исполнитель")
    project = create_project(client, owner["id"])
    label = create_label(client)
    task = create_task(
        client,
        project["id"],
        assignee_id=assignee["id"],
        label_ids=[label["id"]],
    )
    note = create_comment(client, task["id"], author["id"])

    blocked_owner = client.delete(f"/api/v1/users/{owner['id']}")
    assert blocked_owner.status_code == 409
    assert blocked_owner.json()["code"] == "restricted"
    assert client.get(f"/api/v1/users/{owner['id']}").status_code == 200

    blocked_author = client.delete(f"/api/v1/users/{author['id']}")
    assert blocked_author.status_code == 409
    assert client.get(f"/api/v1/comments/{note['id']}").status_code == 200

    freed = client.delete(f"/api/v1/users/{assignee['id']}")
    assert freed.status_code == 204
    assert client.get(f"/api/v1/tasks/{task['id']}").json()["assignee_id"] is None

    assert client.delete(f"/api/v1/labels/{label['id']}").status_code == 204
    assert client.get(f"/api/v1/tasks/{task['id']}").json()["labels"] == []

    assert client.delete(f"/api/v1/tasks/{task['id']}").status_code == 204
    assert client.get(f"/api/v1/comments/{note['id']}").status_code == 404
    assert client.get(f"/api/v1/projects/{project['id']}").status_code == 200

    # Автора уже ничего не держит: комментарий ушёл вместе с задачей.
    assert client.delete(f"/api/v1/users/{author['id']}").status_code == 204

    replacement = create_task(client, project["id"], title="Ещё одна")
    extra = create_comment(client, replacement["id"], owner["id"], body="заметка")
    assert client.delete(f"/api/v1/projects/{project['id']}").status_code == 204
    assert client.get(f"/api/v1/tasks/{replacement['id']}").status_code == 404
    assert client.get(f"/api/v1/comments/{extra['id']}").status_code == 404
    # Проектов не осталось, владельца можно удалить.
    assert client.delete(f"/api/v1/users/{owner['id']}").status_code == 204


def test_alembic_upgrade_on_sqlite_keeps_fk_actions(tmp_path: Path, monkeypatch) -> None:
    url = f"sqlite:///{tmp_path / 'migrated.sqlite'}"
    monkeypatch.setenv("DATABASE_URL", url)
    monkeypatch.setenv("LOG_LEVEL", "WARNING")
    from app.config import get_settings

    get_settings.cache_clear()
    from alembic import command
    from alembic.config import Config

    command.upgrade(Config("alembic.ini"), "head")
    get_settings.cache_clear()

    engine = create_engine(url)
    info = inspect(engine)
    tasks = {
        tuple(fk["constrained_columns"]): fk["options"].get("ondelete")
        for fk in info.get_foreign_keys("tasks")
    }
    projects = {
        tuple(fk["constrained_columns"]): fk["options"].get("ondelete")
        for fk in info.get_foreign_keys("projects")
    }
    comments = {
        tuple(fk["constrained_columns"]): fk["options"].get("ondelete")
        for fk in info.get_foreign_keys("comments")
    }
    links = {
        tuple(fk["constrained_columns"]): fk["options"].get("ondelete")
        for fk in info.get_foreign_keys("task_labels")
    }
    engine.dispose()
    assert tasks[("project_id",)] == "CASCADE"
    assert tasks[("assignee_id",)] == "SET NULL"
    assert projects[("owner_id",)] == "RESTRICT"
    assert comments[("task_id",)] == "CASCADE"
    assert comments[("author_id",)] == "RESTRICT"
    assert links[("task_id",)] == "CASCADE"
    assert links[("label_id",)] == "CASCADE"
