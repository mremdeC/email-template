import logging
import time
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from prometheus_client import Counter, Histogram
from prometheus_fastapi_instrumentator import Instrumentator
from pydantic import BaseModel

from template.engine import EmailTemplateEngine

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(application: FastAPI):
    from template.logging import setup_logging

    setup_logging()
    logger.info("Application started")
    yield
    logger.info("Application shutting down")


app = FastAPI(
    title="Email Template Engine",
    description="Jinja2-based email template rendering engine with REST API and MCP server support.",
    version="0.1.0",
    contact={"name": "Email Template Engine Team"},
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)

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

# Auto-instrument all endpoints with default metrics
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
        logger.warning("Template render failed", extra={"template_name": body.template_name, "error": str(e)})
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
