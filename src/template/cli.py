import os

import uvicorn

from template.api import app
from template.logging import setup_logging


def run_api() -> None:
    setup_logging()
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "8000"))
    uvicorn.run(
        app,
        host=host,
        port=port,
        log_config=None,
        access_log=False,
    )


def run_mcp() -> None:
    import sys
    setup_logging(sys.stderr)
    from template.mcp_server import mcp

    mcp.run()
