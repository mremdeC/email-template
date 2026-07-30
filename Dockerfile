# Unified Dockerfile for running API or MCP, with flexible run commands
FROM python:3.13-slim

WORKDIR /app

# Install uv for fast Python package management
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# Copy dependency definition and lockfile
COPY pyproject.toml uv.lock ./

# Install dependencies first to optimize Docker layer caching (highly recommended)
RUN uv sync --frozen --no-dev --no-install-project

# Copy source, templates and data
COPY src/ src/
COPY templates/ templates/
COPY data/ data/

# Compile/install the project
RUN uv sync --frozen --no-dev

# Port for the FastAPI API
EXPOSE 8000

# Environment variables
ENV HOST=0.0.0.0
ENV PORT=8000
ENV PYTHONUNBUFFERED=1

# Default command to run. Can be overridden via environment variables
# or directly by passing a command (e.g., `docker run <image> uv run template-mcp`)
ENV APP_CMD=template-generate-api

CMD ["sh", "-c", "uv run $APP_CMD"]
