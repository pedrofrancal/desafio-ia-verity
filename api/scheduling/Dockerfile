# Dockerfile for Scheduling FastAPI App
FROM python:3.12-slim AS base

WORKDIR /app

COPY pyproject.toml poetry.toml poetry.lock ./
RUN pip install --no-cache-dir poetry==2.2.1 \
    && poetry install --without dev

COPY . .

ENV PYTHONPATH=/app

EXPOSE 8003

CMD ["poetry", "run", "uvicorn", "api.scheduling.app.main:app", "--host", "0.0.0.0", "--port", "8003"]
