# syntax=docker/dockerfile:1

# --- Build stage: resolve dependencies from uv.lock into a virtualenv ---
FROM python:3.13-slim@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7 AS builder

COPY --from=ghcr.io/astral-sh/uv:0.13.10@sha256:a3ea1357342c1a4bf9a0c53a3deb1b55379aefa037338d8113d5771efa01774f /uv /bin/uv
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=0

WORKDIR /app
# Only the dependency manifests: this layer is cached until they change.
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev --no-install-project

# --- Runtime stage: virtualenv + source, no build tooling ---
FROM python:3.13-slim@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7

# Production defaults: DEBUG off. The secret comes from DJANGO_SECRET_KEY or, if
# unset, from a random key the entrypoint stores in the data volume.
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DJANGO_DEBUG=false \
    DJANGO_SQLITE_PATH=/app/data/db.sqlite3 \
    DJANGO_SECRET_KEY_FILE=/app/data/secret_key

RUN groupadd --system app \
    && useradd --system --gid app --no-create-home app \
    && mkdir -p /app/data \
    && chown app:app /app/data

COPY --from=builder /app/.venv /app/.venv
COPY src/ /app/src/
COPY --chmod=755 docker/entrypoint.sh /entrypoint.sh

WORKDIR /app/src
# collectstatic needs no real secret; the runtime key is resolved at start.
RUN DJANGO_SECRET_KEY=collectstatic-only python manage.py collectstatic --noinput

USER app
EXPOSE 8000
ENTRYPOINT ["/entrypoint.sh"]
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "2", "--access-logfile", "-", "--no-control-socket"]
