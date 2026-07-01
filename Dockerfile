# syntax=docker/dockerfile:1

# --- Build stage: install the package and its dependencies into a venv ---
FROM python:3.11-slim AS builder

ENV PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /build

# Create an isolated virtualenv we can copy into the runtime image.
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Install dependencies first (better layer caching), then the package.
COPY pyproject.toml ./
COPY src ./src
RUN pip install --upgrade pip && pip install .

# --- Runtime stage: minimal image with only the venv and migrations ---
FROM python:3.11-slim AS runtime

ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    APPROVAL_DATABASE_URL="sqlite+aiosqlite:////data/approval.db" \
    APPROVAL_APP_ENV="local"

WORKDIR /app

COPY --from=builder /opt/venv /opt/venv
COPY alembic.ini ./
COPY alembic ./alembic

# Non-root user; /data holds the SQLite file (mounted as a volume).
RUN useradd --create-home --uid 1000 appuser \
    && mkdir -p /data \
    && chown -R appuser:appuser /app /data
USER appuser

EXPOSE 8000

# Apply migrations, then serve. exec keeps uvicorn as PID 1 for clean signals.
ENTRYPOINT ["sh", "-c", "alembic upgrade head && exec uvicorn approval_service.main:app --host 0.0.0.0 --port 8000"]
