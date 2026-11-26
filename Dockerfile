# syntax=docker/dockerfile:1
FROM python:3.11-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Runtime libraries needed by OpenCV / scikit-image wheels.
RUN apt-get update \
    && apt-get install -y --no-install-recommends libglib2.0-0 curl \
    && rm -rf /var/lib/apt/lists/*

# CPU-only PyTorch keeps the image small; swap the index URL for a CUDA build if a GPU is available.
COPY requirements.txt .
RUN pip install torch --index-url https://download.pytorch.org/whl/cpu \
    && pip install -r requirements.txt

COPY ai_engine ./ai_engine
COPY backend ./backend
COPY logger.py ./logger.py

# Run as an unprivileged user; only the data and logs directories are writable.
RUN useradd --create-home --uid 10001 appuser \
    && mkdir -p /app/data /app/logs /app/state \
    && chown -R appuser:appuser /app/data /app/logs /app/state
USER appuser

ENV ENVIRONMENT=production \
    MODEL_WEIGHTS_PATH=/app/ai_engine/weights/attention_unet_arcade.pth \
    DATABASE_URL=sqlite:////app/state/artery_platform.db \
    AUTH_DATABASE_URL=sqlite:////app/state/auth_users.db \
    WEB_CONCURRENCY=2

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=60s --retries=3 \
    CMD curl -fsS http://127.0.0.1:8000/api/v1/health/live || exit 1

CMD ["gunicorn", "backend.app.main:app", "-k", "uvicorn.workers.UvicornWorker", "-b", "0.0.0.0:8000", "--timeout", "120", "--graceful-timeout", "30", "--access-logfile", "-"]
