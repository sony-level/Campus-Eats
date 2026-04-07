# ─── Auth Service Dockerfile ───────────────────────────────────
# Build context: backend/  (to include shared/ module)
# Usage: docker build -f services/auth/Dockerfile -t campus-eats-auth .
# Maintainer: Sony Level
# ───────────────────────────────────────────────────────────────
FROM python:3.13-slim AS base

# Maintainer
LABEL maintainer="Sony Level"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    BACKEND_DIR=/app

WORKDIR /app

# Install system dependencies for psycopg2
RUN apt-get update && \
    apt-get install -y --no-install-recommends gcc libpq-dev && \
    rm -rf /var/lib/apt/lists/*

# Copy shared module first (rarely changes → better cache)
COPY shared/ /app/shared/

# Copy service requirements and install
COPY services/auth/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Copy service code
COPY services/auth/app/ /app/app/
COPY services/auth/alembic.ini /app/alembic.ini
COPY services/auth/migrations/ /app/migrations/

EXPOSE 8001

HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8001/health')" || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8001"]
