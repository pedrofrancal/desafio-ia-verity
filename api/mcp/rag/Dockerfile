# Dockerfile for RAG MCP Server
FROM python:3.12-slim AS base

WORKDIR /app

COPY pyproject.toml poetry.toml poetry.lock ./
RUN pip install --no-cache-dir poetry==2.2.1 \
    && poetry install --without dev

COPY . .

ENV PYTHONPATH=/app
ENV FASTMCP_PORT=8002

EXPOSE 8002

CMD ["poetry", "run", "python", "-m", "api.mcp.rag.app.main"]
