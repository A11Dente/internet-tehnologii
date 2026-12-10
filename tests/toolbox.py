"""Короткие вызовы API для тестов. Падение здесь показывает тело ответа."""

from __future__ import annotations

from typing import Any

from fastapi.testclient import TestClient


def create_user(
    client: TestClient,
    email: str = "ada@example.com",
    full_name: str = "Ада",
    role: str = "member",
) -> dict[str, Any]:
    response = client.post(
        "/api/v1/users",
        json={"email": email, "full_name": full_name, "role": role},
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert isinstance(body, dict)
    return body


def create_project(
    client: TestClient,
    owner_id: int,
    name: str = "Диплом",
    description: str | None = "Черновик",
) -> dict[str, Any]:
    response = client.post(
        "/api/v1/projects",
        json={"name": name, "description": description, "owner_id": owner_id},
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert isinstance(body, dict)
    return body


def create_label(
    client: TestClient,
    name: str = "важно",
    color: str = "#112233",
) -> dict[str, Any]:
    response = client.post("/api/v1/labels", json={"name": name, "color": color})
    assert response.status_code == 201, response.text
    body = response.json()
    assert isinstance(body, dict)
    return body


def create_task(client: TestClient, project_id: int, **extra: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {"title": "Собрать отчёт", "project_id": project_id}
    payload.update(extra)
    response = client.post("/api/v1/tasks", json=payload)
    assert response.status_code == 201, response.text
    body = response.json()
    assert isinstance(body, dict)
    return body


def create_comment(
    client: TestClient,
    task_id: int,
    author_id: int,
    body: str = "Посмотрел черновик",
) -> dict[str, Any]:
    response = client.post(
        "/api/v1/comments",
        json={"body": body, "task_id": task_id, "author_id": author_id},
    )
    assert response.status_code == 201, response.text
    payload = response.json()
    assert isinstance(payload, dict)
    return payload
