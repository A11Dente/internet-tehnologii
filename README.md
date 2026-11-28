# TaskFlow API

REST API для управления проектами, задачами, метками и комментариями команды. Построено на **FastAPI**, **SQLAlchemy 2**, **Alembic** и **PostgreSQL 16** с запуском в **Docker Compose**.

## Запуск проекта

1. Скопируйте пример переменных окружения (при необходимости отредактируйте пароли):
   ```bash
   cp .env.example .env
   ```

2. Соберите и запустите контейнеры:
   ```bash
   docker compose up --build
   ```
   При старте контейнера `api` автоматически применяются миграции `alembic upgrade head`, после чего запускается сервер на порту `8000`.

3. Проверьте работоспособность сервиса:
   ```bash
   curl http://localhost:8000/health
   ```
   Интерактивная документация Swagger UI доступна по адресу `http://localhost:8000/docs`.

## Примеры запросов

### 1. Создание пользователя (`POST /v1/users`)

```bash
curl -X POST http://localhost:8000/v1/users \
  -H "Content-Type: application/json" \
  -d '{
    "email": "ivan@example.com",
    "display_name": "Иван Иванов",
    "role": "admin"
  }'
```

### 2. Создание проекта (`POST /v1/projects`)

```bash
curl -X POST http://localhost:8000/v1/projects \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Backend API",
    "description": "Разработка сервиса TaskFlow"
  }'
```

### 3. Создание и фильтрация задач (`POST` и `GET /v1/tasks`)

```bash
curl -X POST http://localhost:8000/v1/tasks \
  -H "Content-Type: application/json" \
  -d '{
    "project_id": 1,
    "assignee_id": 1,
    "title": "Настроить миграции Alembic",
    "status": "in_progress",
    "priority": "high"
  }'

curl "http://localhost:8000/v1/tasks?project_id=1&status=in_progress"
```

## Остановка

- Остановка контейнеров с сохранением данных БД:
  ```bash
  docker compose down
  ```
- Полная очистка вместе с volume базы данных:
  ```bash
  docker compose down -v
  ```
