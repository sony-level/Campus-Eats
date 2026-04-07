# ─── API Gateway Dockerfile ────────────────────────────────────
# Build context: backend/  (to include shared/ module)
# Usage: docker build -f services/api-gateway/Dockerfile -t campus-eats-gateway .
# Maintainer: Sony Level
# ───────────────────────────────────────────────────────────────
FROM python:3.13-slim AS base

# Maintainer
LABEL maintainer="Sony Level"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    BACKEND_DIR=/app

WORKDIR /app

# Copy shared module first (rarely changes → better cache)
COPY shared/ /app/shared/

# Copy service requirements and install
COPY services/api-gateway/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Copy service code
COPY services/api-gateway/app/ /app/app/

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/livez')" || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
