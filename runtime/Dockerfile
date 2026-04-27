FROM python:3.12-slim

WORKDIR /app

COPY pyproject.toml poetry.toml poetry.lock ./
RUN pip install --no-cache-dir poetry==2.2.1 \
    && poetry install --without dev

COPY . .

ENV PYTHONPATH=/app

CMD ["poetry", "run", "python", "-m", "runtime.cli.app.main", \
     "--spec", "data/fixtures/agent-spec.json", \
     "--image", "data/samples/order.png"]
