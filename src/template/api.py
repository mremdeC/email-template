import logging
import os
import time
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.openapi.utils import get_openapi
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.security import APIKeyHeader
from pydantic import BaseModel

from template.actuator import RENDER_COUNTER, RENDER_DURATION, init_metrics, router as actuator_router
from template.engine import EmailTemplateEngine

logger = logging.getLogger(__name__)

# ── Auth ───────────────────────────────────────────────────────────────

API_TOKEN = os.environ.get("API_TOKEN", "dev-token-123")

# Used only for OpenAPI schema generation
api_key_header = APIKeyHeader(name="X-Nexus-Token", auto_error=False)

_EXCLUDED_PATHS = {"/docs", "/redoc", "/openapi.json", "/openapi", "/health", "/metrics"}


def verify_token(request: Request) -> None:
    if request.url.path in _EXCLUDED_PATHS or request.url.path.startswith("/mcp"):
        return
    token = request.headers.get("X-Nexus-Token")
    if token is None or token != API_TOKEN:
        raise HTTPException(
            status_code=401,
            detail="Invalid or missing X-Nexus-Token",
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
    "All endpoints require the `X-Nexus-Token` header (except docs).",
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
        "X-Nexus-Token": {
            "type": "apiKey",
            "in": "header",
            "name": "X-Nexus-Token",
            "description": "API token for authentication. Default dev token: `dev-token-123`",
        }
    }
    schema["security"] = [{"X-Nexus-Token": []}]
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

# ── Models ─────────────────────────────────────────────────────────────


class RenderRequest(BaseModel):
    template_name: str
    variables: dict[str, Any] = {}


class ListTemplatesResponse(BaseModel):
    templates: list[str]


# ── Tags ───────────────────────────────────────────────────────────────

TEMPLATES_TAG = "Templates"
RENDER_TAG = "Render"

from template.mcp_server import mcp

app.include_router(actuator_router)
init_metrics(app)

# Mount the MCP server over SSE (Server-Sent Events)
app.mount("/mcp", mcp.sse_app())

# ── Endpoints ──────────────────────────────────────────────────────────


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
    response_class=HTMLResponse,
    tags=[RENDER_TAG],
    summary="Render a template",
    description="Render a template with the provided variables and return the HTML.",
)
def render_template(body: RenderRequest) -> HTMLResponse:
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
        return HTMLResponse(content=html, media_type="text/html; charset=utf-8")
    except Exception as e:
        logger.warning(
            "Template render failed",
            extra={"template_name": body.template_name, "error": str(e)},
        )
        raise HTTPException(status_code=400, detail=str(e))
