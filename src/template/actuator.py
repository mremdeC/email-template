import time
from typing import Any

from fastapi import APIRouter
from prometheus_client import Counter, Histogram
from prometheus_fastapi_instrumentator import Instrumentator

router = APIRouter()

_start_time = time.time()

RENDER_COUNTER = Counter(
    "template_renders_total", "Total number of template renders", ["template_name"]
)
RENDER_DURATION = Histogram(
    "template_render_duration_seconds",
    "Time spent rendering a template",
    ["template_name"],
    buckets=(0.001, 0.005, 0.01, 0.025, 0.05, 0.1, 0.5, 1.0, 5.0),
)


def init_metrics(app) -> None:
    Instrumentator().instrument(app).expose(app)


@router.get(
    "/health",
    summary="Health check",
    description="Liveness and readiness probe with service status, version, and uptime.",
)
def health() -> dict[str, Any]:
    return {
        "status": "healthy",
        "version": "0.1.0",
        "uptime_seconds": time.time() - _start_time,
    }
