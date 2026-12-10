"""CRUD, коды ответов, фильтры и постраничная выдача TaskFlow."""

from __future__ import annotations

from fastapi.testclient import TestClient
from tests.toolbox import create_comment, create_label, create_project, create_task, create_user


def test_user_crud_pagination_and_conflicts(client: TestClient) -> None:
    first = create_user(client, email="Ada@Example.com", full_name="Ада")
    assert first["email"] == "ada@example.com"
    assert (
        client.post(
            "/api/v1/users",
            json={"email": "ada@example.com", "full_name": "Дубль"},
        ).status_code
        == 409
    )
    assert (
        client.post("/api/v1/users", json={"email": "не почта", "full_name": "Ада"}).status_code
        == 422
    )
    assert (
        client.post(
            "/api/v1/users",
            json={"email": "b@example.com", "full_name": "  ", "role": "member"},
        ).status_code
        == 422
    )

    create_user(client, email="b@example.com", full_name="Борис", role="lead")
    create_user(client, email="c@example.com", full_name="Вера", role="guest")
    listed = client.get("/api/v1/users", params={"page": 1, "page_size": 2})
    assert listed.status_code == 200
    body = listed.json()
    assert body["total"] == 3
    assert len(body["items"]) == 2
    assert client.get("/api/v1/users", params={"page": 0}).status_code == 422
    leads = client.get("/api/v1/users", params={"role": "lead", "q": "бор"})
    assert leads.json()["total"] == 1

    patched = client.patch(f"/api/v1/users/{first['id']}", json={"full_name": "Ада Л."})
    assert patched.status_code == 200
    assert patched.json()["email"] == first["email"]
    assert patched.json()["full_name"] == "Ада Л."
    assert "X-Request-Id" in patched.headers

    missing = client.get("/api/v1/users/9999")
    assert missing.status_code == 404
    assert missing.json()["code"] == "not_found"
    assert client.patch(f"/api/v1/users/{first['id']}", json={"nickname": "x"}).status_code == 422
    assert client.patch(f"/api/v1/users/{first['id']}", json={"full_name": None}).status_code == 422


def test_projects_and_labels(client: TestClient) -> None:
    owner = create_user(client)
    other = create_user(client, email="other@example.com", full_name="Оля")
    assert (
        client.post(
            "/api/v1/projects",
            json={"name": "Пусто", "owner_id": 999},
        ).status_code
        == 404
    )

    project = create_project(client, owner["id"], name="Диплом")
    assert (
        client.post(
            "/api/v1/projects",
            json={"name": "Диплом", "owner_id": owner["id"]},
        ).status_code
        == 409
    )
    second = create_project(client, other["id"], name="Диплом")
    assert second["id"] != project["id"]

    renamed = client.patch(
        f"/api/v1/projects/{project['id']}",
        json={"description": None, "name": "Диплом 2"},
    )
    assert renamed.status_code == 200
    assert renamed.json()["description"] is None
    assert renamed.json()["name"] == "Диплом 2"
    found = client.get("/api/v1/projects", params={"owner_id": owner["id"], "q": "диплом"})
    assert found.json()["total"] == 1

    label = create_label(client, name="Срочно", color="#ab12ef")
    assert label["color"] == "#AB12EF"
    assert (
        client.post("/api/v1/labels", json={"name": "Срочно", "color": "#000000"}).status_code
        == 409
    )
    assert client.post("/api/v1/labels", json={"name": "цвет", "color": "red"}).status_code == 422
    updated = client.patch(f"/api/v1/labels/{label['id']}", json={"name": "огонь"})
    assert updated.status_code == 200
    assert updated.json()["color"] == "#AB12EF"
    assert client.get("/api/v1/labels", params={"q": "ого"}).json()["total"] == 1


def test_task_filters_partial_update_and_comments(client: TestClient) -> None:
    owner = create_user(client)
    worker = create_user(client, email="worker@example.com", full_name="Глеб")
    project = create_project(client, owner["id"])
    other = create_project(client, owner["id"], name="Другой")
    urgent = create_label(client, name="срочно")
    quiet = create_label(client, name="потом", color="#445566")

    assert client.post("/api/v1/tasks", json={"title": "x", "project_id": 999}).status_code == 404
    task = create_task(
        client,
        project["id"],
        description="Черновик отчёта",
        status="active",
        priority="high",
        due_on="2026-12-01",
        assignee_id=worker["id"],
        label_ids=[urgent["id"], urgent["id"]],
    )
    assert task["status"] == "active"
    assert [item["id"] for item in task["labels"]] == [urgent["id"]]
    create_task(
        client,
        other["id"],
        title="Позже",
        status="backlog",
        priority="low",
        due_on="2026-12-20",
        label_ids=[quiet["id"]],
    )
    assert (
        client.post(
            "/api/v1/tasks",
            json={"title": "нет метки", "project_id": project["id"], "label_ids": [999]},
        ).status_code
        == 404
    )

    filtered = client.get(
        "/api/v1/tasks",
        params={
            "project_id": project["id"],
            "status": "active",
            "priority": "high",
            "assignee_id": worker["id"],
            "label_id": urgent["id"],
            "q": "отч",
            "due_before": "2026-12-10",
        },
    )
    assert filtered.status_code == 200
    assert filtered.json()["total"] == 1
    assert filtered.json()["items"][0]["id"] == task["id"]

    patched = client.patch(
        f"/api/v1/tasks/{task['id']}",
        json={"title": "Сдать отчёт", "assignee_id": None, "label_ids": []},
    )
    assert patched.status_code == 200
    assert patched.json()["title"] == "Сдать отчёт"
    assert patched.json()["description"] == "Черновик отчёта"
    assert patched.json()["assignee_id"] is None
    assert patched.json()["labels"] == []

    note = create_comment(client, task["id"], owner["id"])
    assert (
        client.post(
            "/api/v1/comments",
            json={"body": "x", "task_id": task["id"], "author_id": 999},
        ).status_code
        == 404
    )
    edited = client.patch(f"/api/v1/comments/{note['id']}", json={"body": "Готово"})
    assert edited.status_code == 200
    assert edited.json()["author_id"] == owner["id"]
    listed = client.get(
        "/api/v1/comments", params={"task_id": task["id"], "author_id": owner["id"]}
    )
    assert listed.json()["total"] == 1

    assert client.delete(f"/api/v1/comments/{note['id']}").status_code == 204
    assert client.get(f"/api/v1/comments/{note['id']}").status_code == 404
    assert client.delete(f"/api/v1/tasks/{task['id']}").status_code == 204
    assert client.get(f"/api/v1/tasks/{task['id']}").status_code == 404
    assert client.get(f"/api/v1/projects/{project['id']}").status_code == 200


def test_root_and_unknown_status(client: TestClient) -> None:
    root = client.get("/")
    assert root.status_code == 200
    assert "Тетрис" in root.json()["hint"]
    assert client.get("/api/v1/tasks", params={"status": "nope"}).status_code == 422
