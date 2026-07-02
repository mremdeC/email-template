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

All API endpoints (except `/docs`, `/redoc`, `/openapi.json`) require the `X-Token` header.

| Header | Value |
|---|---|
| `X-Token` | API token (default dev: `dev-token-123`) |

Override the token via the `API_TOKEN` environment variable.

### Swagger UI

Open `/docs` in a browser, click **Authorize**, enter the token, and all requests from Swagger will include the `X-Token` header automatically.

## API Endpoints

| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/health` | Yes | Liveness/readiness probe |
| `GET` | `/templates` | Yes | List available template files |
| `POST` | `/render` | Yes | Render a template with variables (JSON body) |
| `GET` | `/preview/{template_name}` | Yes | Preview a template via query params |
| `POST` | `/preview` | Yes | Preview a template via POST body |
| `GET` | `/metrics` | Yes | Prometheus metrics |
| `GET` | `/docs` | No | Swagger UI |
| `GET` | `/redoc` | No | ReDoc |
| `GET` | `/openapi.json` | No | OpenAPI schema |

### Interactive API Docs

| URL | Description |
|---|---|
| `/docs` | Swagger UI — interactive API explorer |
| `/redoc` | ReDoc — alternative rendered docs |
| `/openapi.json` | OpenAPI 3.1 schema (machine-readable) |

Open [http://localhost:8000/docs](http://localhost:8000/docs) after starting the server.

### POST `/render`

```json
{
  "template_name": "welcome.html.j2",
  "variables": {
    "name": "Alice",
    "product_name": "Nexus",
    "dashboard_url": "https://example.com"
  }
}
```

### GET `/preview/{template_name}?name=Alice&product_name=Nexus`

Returns raw HTML — ideal for testing in the browser.

## Quick Start

```bash
# Install dependencies
uv sync

# Run the API server
uv run template-api

# Health check
curl -H "X-Token: dev-token-123" http://127.0.0.1:8000/health

# Render a template
curl -X POST http://127.0.0.1:8000/render \
  -H "X-Token: dev-token-123" \
  -H "Content-Type: application/json" \
  -d '{"template_name": "welcome.html.j2", "variables": {"name": "Alice", "product_name": "Nexus", "dashboard_url": "https://example.com"}}'

# Prometheus metrics
curl -H "X-Token: dev-token-123" http://127.0.0.1:8000/metrics

# Preview — open in browser (requires header, use Swagger UI or curl)
curl -H "X-Token: dev-token-123" 'http://127.0.0.1:8000/preview/welcome.html.j2?name=Alice'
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
| `API_TOKEN` | `dev-token-123` | Token for `X-Token` header auth |
| `LOGGING_SERVICE` | `email-template-engine` | Service name in log records |
| `ENV` | `development` | Environment tag in log records |
| `TEMPLATE_API_URL` | `http://127.0.0.1:8000` | API base URL (MCP server) |
| `HOST` | `127.0.0.1` | Server bind address |
| `PORT` | `8000` | Server port |

## Logging

All logs are written as JSON lines (Logstash-compatible) to stdout. Each entry includes:

```json
{
  "asctime": "2026-07-02T11:29:18+0000",
  "name": "template.api",
  "levelname": "INFO",
  "message": "Template rendered",
  "template_name": "welcome.html.j2",
  "duration_ms": 4.37,
  "html_length": 312,
  "service": "email-template-engine",
  "environment": "development",
  "logger": "template.api"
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

## Build with Docker

```bash
docker compose build
docker compose up

# API available at http://localhost:8000
# Swagger UI at http://localhost:8000/docs
```

To stop:

```bash
docker compose down
```

## Prometheus + Logstash Integration (external)

Filebeat or Logstash can tail the Docker container's stdout. Example Logstash input:

```text
input {
  docker {
    container_id => "template-api-1"
    codec => json
  }
}
output {
  elasticsearch { ... }
}
```

## Project Layout

```
templates/               # Default Jinja template directory
  welcome.html.j2
  notification.html.j2
src/template/            # Package source
  engine.py              # Core EmailTemplateEngine class
  api.py                 # FastAPI application
  mcp_server.py          # MCP server (calls the API via httpx)
  cli.py                 # CLI entry points
  logging.py             # JSON logging configuration
tests/                   # Pytest tests
  test_engine.py
  test_api.py
```
