import logging
import os
import time
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.openapi.utils import get_openapi
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.security import APIKeyHeader
from prometheus_client import Counter, Histogram
from prometheus_fastapi_instrumentator import Instrumentator
from pydantic import BaseModel

from template.engine import EmailTemplateEngine

logger = logging.getLogger(__name__)

# ── Auth ───────────────────────────────────────────────────────────────

API_TOKEN = os.environ.get("API_TOKEN", "dev-token-123")

# Used only for OpenAPI schema generation
api_key_header = APIKeyHeader(name="X-Token", auto_error=False)

_EXCLUDED_PATHS = {"/docs", "/redoc", "/openapi.json", "/openapi"}


def verify_token(request: Request) -> None:
    if request.url.path in _EXCLUDED_PATHS:
        return
    token = request.headers.get("X-Token")
    if token is None or token != API_TOKEN:
        raise HTTPException(
            status_code=401,
            detail="Invalid or missing X-Token",
            headers={"WWW-Authenticate": "Bearer"},
        )


# ── Lifespan ───────────────────────────────────────────────────────────


@asynccontextmanager
async def lifespan(application: FastAPI):
    from template.logging import setup_logging

    setup_logging()
    logger.info("Application started")
    yield
    logger.info("Application shutting down")


# ── App ────────────────────────────────────────────────────────────────

app = FastAPI(
    title="Email Template Engine",
    description="Jinja2-based email template rendering engine with REST API and MCP server support. "
    "All endpoints require the `X-Token` header (except docs).",
    version="0.1.0",
    contact={"name": "Email Template Engine Team"},
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)

# OpenAPI security scheme — adds "Authorize" button in Swagger UI


def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema
    schema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        contact=app.contact,
        routes=app.routes,
    )
    schema.setdefault("components", {})["securitySchemes"] = {
        "X-Token": {
            "type": "apiKey",
            "in": "header",
            "name": "X-Token",
            "description": "API token for authentication. Default dev token: `dev-token-123`",
        }
    }
    schema["security"] = [{"X-Token": []}]
    app.openapi_schema = schema
    return app.openapi_schema


app.openapi = custom_openapi

# Auth middleware — runs on every request


@app.middleware("http")
async def auth_middleware(request: Request, call_next):
    try:
        verify_token(request)
    except HTTPException as exc:
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.detail},
            headers=exc.headers,
        )
    return await call_next(request)


# ── Engine ─────────────────────────────────────────────────────────────

engine = EmailTemplateEngine()

_start_time = time.time()

# ── Prometheus custom metrics ──────────────────────────────────────────

RENDER_COUNTER = Counter(
    "template_renders_total", "Total number of template renders", ["template_name"]
)
RENDER_DURATION = Histogram(
    "template_render_duration_seconds",
    "Time spent rendering a template",
    ["template_name"],
    buckets=(0.001, 0.005, 0.01, 0.025, 0.05, 0.1, 0.5, 1.0, 5.0),
)

Instrumentator().instrument(app).expose(app)

# ── Models ─────────────────────────────────────────────────────────────


class RenderRequest(BaseModel):
    template_name: str
    variables: dict[str, Any] | None = None


class RenderResponse(BaseModel):
    html: str


class ListTemplatesResponse(BaseModel):
    templates: list[str]


# ── Tags ───────────────────────────────────────────────────────────────

TEMPLATES_TAG = "Templates"
RENDER_TAG = "Render"
PREVIEW_TAG = "Preview"
SYSTEM_TAG = "System"

# ── Endpoints ──────────────────────────────────────────────────────────


@app.get(
    "/health",
    tags=[SYSTEM_TAG],
    summary="Health check",
    description="Liveness and readiness probe with service status, version, and uptime.",
)
def health() -> dict[str, Any]:
    return {
        "status": "healthy",
        "version": "0.1.0",
        "uptime_seconds": time.time() - _start_time,
        "templates_available": len(engine.list_templates()),
    }


@app.get(
    "/templates",
    response_model=ListTemplatesResponse,
    tags=[TEMPLATES_TAG],
    summary="List available templates",
    description="Returns a list of all template files found in the templates directory.",
)
def list_templates() -> ListTemplatesResponse:
    return ListTemplatesResponse(templates=engine.list_templates())


@app.post(
    "/render",
    response_model=RenderResponse,
    tags=[RENDER_TAG],
    summary="Render a template",
    description="Render a template with the provided variables and return the HTML as JSON.",
)
def render_template(body: RenderRequest) -> RenderResponse:
    try:
        start = time.monotonic()
        html = engine.render(body.template_name, body.variables)
        duration = time.monotonic() - start
        RENDER_COUNTER.labels(template_name=body.template_name).inc()
        RENDER_DURATION.labels(template_name=body.template_name).observe(duration)
        logger.info(
            "Template rendered",
            extra={
                "template_name": body.template_name,
                "duration_ms": round(duration * 1000, 2),
                "html_length": len(html),
            },
        )
        return RenderResponse(html=html)
    except Exception as e:
        logger.warning(
            "Template render failed",
            extra={"template_name": body.template_name, "error": str(e)},
        )
        raise HTTPException(status_code=400, detail=str(e))


@app.get(
    "/preview/{template_name:path}",
    response_class=HTMLResponse,
    tags=[PREVIEW_TAG],
    summary="Preview a template (GET)",
    description="Render a template with query string variables and return raw HTML for browser preview.",
)
def preview_get(template_name: str, request: Request) -> str:
    try:
        variables = dict(request.query_params)
        html = engine.render(template_name, variables or None)
        logger.info("Preview rendered (GET)", extra={"template_name": template_name})
        return html
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post(
    "/preview",
    response_class=HTMLResponse,
    tags=[PREVIEW_TAG],
    summary="Preview a template (POST)",
    description="Render a template with JSON body variables and return raw HTML for browser preview.",
)
def preview_post(body: RenderRequest) -> str:
    try:
        html = engine.render(body.template_name, body.variables)
        logger.info("Preview rendered (POST)", extra={"template_name": body.template_name})
        return html
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
