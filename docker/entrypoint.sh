#!/bin/sh
# Сначала схема, потом процесс. PostgreSQL к этому моменту уже проходит healthcheck.
set -eu
alembic upgrade head
exec uvicorn app.main:app --host 0.0.0.0 --port 8000
