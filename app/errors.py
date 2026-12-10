"""Ошибки предметной области и перевод их в ответы HTTP."""

from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


class FlowError(Exception):
    """Ожидаемый отказ: не найдено, конфликт, пустое обязательное поле."""

    def __init__(self, status_code: int, message: str, code: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.message = message
        self.code = code


def register_handlers(app: FastAPI) -> None:
    """Подключить обработчики. Уровни журнала здесь разные специально."""

    log = logging.getLogger("taskflow.api")

    @app.exception_handler(FlowError)
    async def on_flow(request: Request, exc: FlowError) -> JSONResponse:
        if exc.status_code >= 500:
            log.error(
                "%s %s -> %s %s",
                request.method,
                request.url.path,
                exc.status_code,
                exc.message,
            )
        else:
            log.warning(
                "%s %s -> %s %s",
                request.method,
                request.url.path,
                exc.status_code,
                exc.message,
            )
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.message, "code": exc.code},
        )

    @app.exception_handler(RequestValidationError)
    async def on_validation(request: Request, exc: RequestValidationError) -> JSONResponse:
        detail = jsonable_encoder(exc.errors())
        log.warning(
            "ошибка валидации %s %s: %s",
            request.method,
            request.url.path,
            detail,
        )
        return JSONResponse(status_code=422, content={"detail": detail})

    @app.exception_handler(Exception)
    async def on_unexpected(request: Request, exc: Exception) -> JSONResponse:
        log.exception("необработанная ошибка %s %s", request.method, request.url.path)
        return JSONResponse(
            status_code=500,
            content={"detail": "Внутренняя ошибка сервера", "code": "error"},
        )
