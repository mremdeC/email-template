# Email Template Engine

Jinja2-based email template engine with a FastAPI REST API and an MCP server for AI agents.

## Used Python Packages

| Package | Purpose |
|---|---|
| `jinja2` | Template rendering engine |
| `fastapi` | REST API framework |
| `uvicorn` | ASGI server |
| `mcp` | Model Context Protocol server SDK |
| `httpx` | HTTP client (used by MCP server to call the API) |
| `prometheus-fastapi-instrumentator` | Auto-instrumentation for Prometheus metrics |
| `python-json-logger` | JSON (Logstash-compatible) log output |
| `pydantic-settings` | Configuration management |

## Authentication

All API endpoints (except `/docs`, `/redoc`, `/openapi.json`) require the `X-Nexus-Token` header.

| Header | Value |
|---|---|
| `X-Nexus-Token` | API token (default dev: `dev-token-123`) |

Override the token via the `API_TOKEN` environment variable.

### Swagger UI

Open `/docs` in a browser, click **Authorize**, enter the token, and all requests from Swagger will include the `X-Nexus-Token` header automatically.

## API Endpoints

| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/health` | Yes | Liveness/readiness probe |
| `GET` | `/templates` | Yes | List available template files |
| `POST` | `/render` | Yes | Render email_digest.html with data from email_digest.json |
| `GET` | `/metrics` | Yes | Prometheus metrics |
| `GET` | `/docs` | No | Swagger UI |
| `GET` | `/redoc` | No | ReDoc |
| `GET` | `/openapi.json` | No | OpenAPI schema |

### POST `/render`

Renders a template with the provided variables.

**Request:**

```json
{
  "template_name": "email_digest.html",
  "variables": {
    "overview": {
      "total_mentions": "12,480",
      "reach": "3.9M",
      "net_sentiment": "+23",
      "sentiment_split": {
        "positive": 70,
        "neutral": 18,
        "negtive": 12
      },
      "message": "Negative mentions rose 9% over the previous period."
    },
    "insights_summary": "Mit dem iX3 ist die 800-Volt-Plattform 2025 an den Start gegangen...",
    "trending_topics": [
      {
        "topic": "Product reliability",
        "mentions": "2,180",
        "change": "+18",
        "sentiment": "positive"
      }
    ]
  }
}
```

**Response:**

```json
{
  "html": "<!doctype html>..."
}
```

### GET `/health`

```json
{
  "status": "healthy",
  "version": "0.1.0",
  "uptime_seconds": 123.45,
  "templates_available": 1
}
```

### GET `/templates`

```json
{
  "templates": ["email_digest.html"]
}
```

## Quick Start

### Local

```bash
# Install dependencies
uv sync

# Run the API server
uv run template-generate-api

# Health check
curl -H "X-Nexus-Token: dev-token-123" http://127.0.0.1:8000/health

# Render the email digest
curl -X POST http://127.0.0.1:8000/render \
  -H "X-Nexus-Token: dev-token-123" \
  -H "Content-Type: application/json" \
  -d '{"template_name": "email_digest.html", "variables": {"overview": {"total_mentions": "12,480", "reach": "3.9M", "net_sentiment": "+23", "sentiment_split": {"positive": 70, "neutral": 18, "negtive": 12}, "message": "Alert message"}, "insights_summary": "Summary text", "trending_topics": []}}'

# List templates
curl -H "X-Nexus-Token: dev-token-123" http://127.0.0.1:8000/templates

# Prometheus metrics
curl -H "X-Nexus-Token: dev-token-123" http://127.0.0.1:8000/metrics
```

### Docker

```bash
# Build and start
docker compose up --build

# API available at http://localhost:8000
# Swagger UI at http://localhost:8000/docs

# Render from host
curl -X POST http://localhost:8000/render \
  -H "X-Nexus-Token: dev-token-123" \
  -H "Content-Type: application/json" \
  -d '{"template_name": "email_digest.html", "variables": {"overview": {"total_mentions": "12,480", "reach": "3.9M", "net_sentiment": "+23", "sentiment_split": {"positive": 70, "neutral": 18, "negtive": 12}, "message": "Alert message"}, "insights_summary": "Summary text", "trending_topics": []}}'

# Stop
docker compose down
```

## MCP Server

The MCP server exposes two tools (`list_templates`, `render_template`) that call the API via HTTP. Start it after the API is running:

```bash
uv run template-mcp
```

Configure the API URL via the `TEMPLATE_API_URL` environment variable (default: `http://127.0.0.1:8000`).

## Environment Variables

| Variable | Default | Description |
|---|---|---|
| `API_TOKEN` | `dev-token-123` | Token for `X-Nexus-Token` header auth |
| `LOGGING_SERVICE` | `email-template-engine` | Service name in log records |
| `ENV` | `development` | Environment tag in log records |
| `TEMPLATE_API_URL` | `http://127.0.0.1:8000` | API base URL (MCP server) |
| `HOST` | `127.0.0.1` | Server bind address |
| `PORT` | `8000` | Server port |

## Logging

All logs are written as JSON lines (Logstash-compatible) to stdout:

```json
{
  "@version": "1",
  "type": "email-template-engine",
  "@timestamp": "2026-07-02T11:29:18+0000",
  "logger_name": "template.api",
  "level": "INFO",
  "message": "Template rendered",
  "template_name": "email_digest.html",
  "duration_ms": 4.37,
  "html_length": 312,
  "service": "email-template-engine",
  "environment": "development"
}
```

## Prometheus Metrics

Custom metrics exposed at `/metrics`:

| Metric | Type | Labels | Description |
|---|---|---|---|
| `template_renders_total` | Counter | `template_name` | Total renders per template |
| `template_render_duration_seconds` | Histogram | `template_name` | Render latency per template |

Plus all default HTTP metrics from `prometheus-fastapi-instrumentator` (request count, latency, etc.).

## Run Tests

```bash
uv run pytest
```

## Project Layout

```
templates/               # Jinja template directory
  email_digest.html
data/                    # JSON data files
  email_digest.json
src/template/            # Package source
  engine.py              # Core EmailTemplateEngine class
  api.py                 # FastAPI application
  mcp_server.py          # MCP server (calls the API via httpx)
  email_digest_parser.py # Email digest JSON parser
  cli.py                 # CLI entry points
  logging.py             # JSON logging configuration
tests/                   # Pytest tests
  test_api.py
```
