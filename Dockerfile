FROM python:3.13-slim

WORKDIR /app

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

COPY pyproject.toml uv.lock .
COPY src/ src/
COPY templates/ templates/
COPY data/ data/

RUN uv sync --frozen --no-dev

ENV APP_CMD=template-generate-api

EXPOSE 8000

CMD ["sh", "-c", "uv run $APP_CMD"]
