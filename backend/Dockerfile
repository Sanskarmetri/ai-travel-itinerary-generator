FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    DATABASE_PATH=/app/data/travel.db

WORKDIR /app

RUN groupadd --system wanderly \
    && useradd --system --gid wanderly --create-home wanderly

COPY backend/requirements.txt /app/backend/requirements.txt
RUN pip install --no-cache-dir -r /app/backend/requirements.txt

# Mirror the repository layout so config.ROOT resolves to /app and the
# database schema is found at /app/database/schema.sql.
COPY backend/app /app/backend/app
COPY database /app/database

RUN mkdir -p /app/data && chown -R wanderly:wanderly /app

WORKDIR /app/backend
USER wanderly

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health')"

# SQLite is a single-writer database. Use one worker here; move to PostgreSQL
# before scaling to multiple backend replicas.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
