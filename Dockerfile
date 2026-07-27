FROM python:3.13-slim

WORKDIR /app

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

COPY pyproject.toml uv.lock .
COPY main.py .
COPY src/ src/
COPY templates/ templates/
COPY data/ data/

RUN uv sync --frozen --no-dev

EXPOSE 8000

CMD ["uv", "run", "template-generator"]
