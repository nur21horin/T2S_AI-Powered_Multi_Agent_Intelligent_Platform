# syntax=docker/dockerfile:1
# Production Dockerfile for the T2S FastAPI backend.
#
# Build context: repository root (one level above t2s-backend).
# Build:  docker build -t t2s-backend -f t2s-backend/Dockerfile .
#
# The FastAPI backend is the ONLY component that accesses Neon PostgreSQL.
# The Next.js frontend is NOT included in this image.

FROM python:3.11-slim AS base

# Python runtime hints
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8000

WORKDIR /app

# System packages: minimal, no build tooling needed because requirements use
# pre-built wheels (psycopg[binary], argon2-cffi ship manylinux wheels).
RUN apt-get update && apt-get install -y --no-install-recommends \
        ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Non-root user for running the application
RUN groupadd -r appuser && useradd -r -g appuser -d /app -s /usr/sbin/nologin appuser

# ---------------------------------------------------------------------------
# Python dependencies
# ---------------------------------------------------------------------------
# Copy the root package manifest + AI package first so the editable dependency
# `-e ..` in t2s-backend/requirements.txt resolves to the repository root
# (where pyproject.toml and the AI package live).
COPY pyproject.toml /app/pyproject.toml
COPY AI /app/AI

# Copy backend requirements
COPY t2s-backend/requirements.txt /app/t2s-backend/requirements.txt

WORKDIR /app/t2s-backend

# Install dependencies (includes the root editable package via `-e ..`)
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# ---------------------------------------------------------------------------
# Application source
# ---------------------------------------------------------------------------
COPY t2s-backend/app /app/t2s-backend/app

# Non-root user owns the application directory
RUN chown -R appuser:appuser /app

USER appuser

# ASGI application path: app.main:app
# Verified: t2s-backend/app/main.py defines module-level `app = create_app()`
CMD uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}"
