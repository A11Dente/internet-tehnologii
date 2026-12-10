"""Живость сервиса. Проверка настоящая: SELECT 1, иначе 503."""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.deps import get_db

router = APIRouter(tags=["health"])
logger = logging.getLogger("taskflow.health")


@router.get("/health")
def health(session: Session = Depends(get_db)) -> JSONResponse:
    try:
        session.execute(text("SELECT 1"))
    except Exception:
        logger.critical("проверка /health: база недоступна", exc_info=True)
        return JSONResponse(
            status_code=503,
            content={"status": "down", "database": "unavailable"},
        )
    logger.debug("проверка /health: SELECT 1 прошёл")
    return JSONResponse(status_code=200, content={"status": "ok", "database": "up"})
