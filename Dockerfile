# Зависимости ставятся в отдельном слое, сервер работает не от root.
FROM python:3.12-slim AS build

WORKDIR /wheels
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

RUN useradd --create-home --uid 10001 --shell /usr/sbin/nologin flow

WORKDIR /app
COPY --from=build /install /usr/local
COPY --chown=flow:flow app ./app
COPY --chown=flow:flow tetris ./tetris
COPY --chown=flow:flow alembic ./alembic
COPY --chown=flow:flow alembic.ini .
COPY docker/entrypoint.sh /entrypoint.sh
RUN chmod 0755 /entrypoint.sh && chown flow:flow /entrypoint.sh

USER flow
EXPOSE 8000
ENTRYPOINT ["sh", "/entrypoint.sh"]
