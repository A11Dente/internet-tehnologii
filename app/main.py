"""Сборка FastAPI: журнал, база, журналирование запросов и маршруты."""

from __future__ import annotations

import logging
import time
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import FastAPI
from sqlalchemy import text
from sqlalchemy.orm import Session, sessionmaker
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.config import Settings, get_settings
from app.database import make_engine
from app.errors import register_handlers
from app.logging_config import configure_logging
from app.routers.comments import router as comments_router
from app.routers.health import router as health_router
from app.routers.labels import router as labels_router
from app.routers.projects import router as projects_router
from app.routers.tasks import router as tasks_router
from app.routers.users import router as users_router

logger = logging.getLogger("taskflow")


class AccessLogMiddleware:
    """Время запроса и короткий идентификатор в заголовке X-Request-Id.

    Чистый ASGI, без BaseHTTPMiddleware: тот перехватывает исключения
    и не даёт обработчику вернуть честный ответ 500.
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        started = time.perf_counter()
        request_id = uuid4().hex[:12]
        method = str(scope.get("method", ""))
        path = str(scope.get("path", ""))
        query = scope.get("query_string", b"")
        query_text = query.decode() if isinstance(query, bytes) else str(query)
        http_log = logging.getLogger("taskflow.http")
        http_log.debug("-> %s %s id=%s query=%s", method, path, request_id, query_text)
        status_code = 500

        async def send_with_id(message: Message) -> None:
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = int(message["status"])
                headers = list(message.get("headers", []))
                headers.append((b"x-request-id", request_id.encode()))
                message = {**message, "headers": headers}
            await send(message)

        try:
            await self.app(scope, receive, send_with_id)
        except Exception:
            elapsed_ms = (time.perf_counter() - started) * 1000
            http_log.error(
                "сбой %s %s id=%s за %.1f мс",
                method,
                path,
                request_id,
                elapsed_ms,
                exc_info=True,
            )
            raise
        elapsed_ms = (time.perf_counter() - started) * 1000
        http_log.info(
            "<- %s %s статус %s id=%s %.1f мс",
            method,
            path,
            status_code,
            request_id,
            elapsed_ms,
        )


def create_app(settings: Settings | None = None) -> FastAPI:
    """Собрать приложение. Тесты передают свой Settings с SQLite."""

    cfg = settings or get_settings()
    configure_logging(cfg)
    engine = make_engine(cfg.database_url)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False, class_=Session)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        logger.info("старт %s", cfg.app_name)
        try:
            with engine.connect() as connection:
                connection.execute(text("SELECT 1"))
            logger.info("база отвечает на старте")
        except Exception:
            logger.critical("база недоступна при старте", exc_info=True)
        yield
        logger.info("остановка %s", cfg.app_name)
        engine.dispose()

    app = FastAPI(
        title=cfg.app_name,
        version="1.0.0",
        summary="Учёт проектов, задач, меток и комментариев",
        lifespan=lifespan,
    )
    app.state.engine = engine
    app.state.session_factory = factory
    app.state.settings = cfg
    app.add_middleware(AccessLogMiddleware)
    register_handlers(app)
    app.include_router(health_router)
    for resource in (
        users_router,
        projects_router,
        tasks_router,
        labels_router,
        comments_router,
    ):
        app.include_router(resource, prefix="/api/v1")

    @app.get("/", tags=["meta"])
    def root() -> dict[str, str]:
        return {
            "service": cfg.app_name,
            "health": "/health",
            "docs": "/docs",
            "hint": "Тетрис запускается отдельно: python -m tetris",
        }

    return app


app = create_app()
