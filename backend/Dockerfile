FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:0.12.3 /uv /usr/local/bin/uv

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev
COPY app ./app
COPY integrations ./integrations

CMD [".venv/bin/uvicorn", "app.main:app", "--host", "0.0.0.0", "--reload", "--no-access-log"]
