from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app

SQLALCHEMY_DATABASE_URL = "sqlite://"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)


@event.listens_for(engine, "connect")
def set_sqlite_pragma(dbapi_connection, _connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture()
def client() -> Generator[TestClient, None, None]:
    Base.metadata.create_all(bind=engine)

    def override_get_db() -> Generator[Session, None, None]:
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)


def test_health(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "up"}


def test_crud_and_cascade_flow(client: TestClient) -> None:
    # 1. Создание пользователя, проекта и метки
    user_res = client.post(
        "/v1/users",
        json={"email": "alice@example.com", "display_name": "Alice", "role": "admin"},
    )
    assert user_res.status_code == 201
    user_id = user_res.json()["id"]

    # Проверка дубликата email (409)
    dup_res = client.post(
        "/v1/users",
        json={"email": "alice@example.com", "display_name": "Alice 2"},
    )
    assert dup_res.status_code == 409

    proj_res = client.post(
        "/v1/projects",
        json={"name": "TaskFlow Core", "description": "Main backend"},
    )
    assert proj_res.status_code == 201
    project_id = proj_res.json()["id"]

    label_res = client.post("/v1/labels", json={"name": "backend", "color": "#10b981"})
    assert label_res.status_code == 201
    label_id = label_res.json()["id"]

    # 2. Создание задачи и комментария
    task_res = client.post(
        "/v1/tasks",
        json={
            "project_id": project_id,
            "assignee_id": user_id,
            "label_id": label_id,
            "title": "Implement REST API",
            "priority": "high",
        },
    )
    assert task_res.status_code == 201
    task_id = task_res.json()["id"]

    comment_res = client.post(
        "/v1/comments",
        json={"task_id": task_id, "author_id": user_id, "body": "Looks good!"},
    )
    assert comment_res.status_code == 201

    # Запрет удаления автора с комментариями (RESTRICT -> 409)
    del_user_res = client.delete(f"/v1/users/{user_id}")
    assert del_user_res.status_code == 409

    # Фильтрация задач
    filter_res = client.get(f"/v1/tasks?project_id={project_id}&status=open")
    assert filter_res.status_code == 200
    assert len(filter_res.json()) == 1

    # Частичное обновление задачи (PATCH)
    patch_res = client.patch(f"/v1/tasks/{task_id}", json={"status": "done"})
    assert patch_res.status_code == 200
    assert patch_res.json()["status"] == "done"

    # Удаление проекта каскадно удаляет задачу и комментарий
    del_proj_res = client.delete(f"/v1/projects/{project_id}")
    assert del_proj_res.status_code == 204
    assert client.get(f"/v1/tasks/{task_id}").status_code == 404
