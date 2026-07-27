import multiprocessing
import os
import signal
import sys
import time

import httpx
import uvicorn

from template.api import app
from template.logging import setup_logging


def run_api() -> None:
    setup_logging()
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "8000"))
    uvicorn.run(app, host=host, port=port, log_config=None, access_log=False)


def run_mcp() -> None:
    from template.mcp_server import mcp

    mcp.run()


def wait_for_api(url: str, timeout: int = 30) -> None:
    for _ in range(timeout):
        try:
            httpx.get(url, timeout=2)
            return
        except httpx.RequestError:
            time.sleep(1)
    print(f"API not ready after {timeout}s, starting MCP anyway")


def main() -> None:
    api_url = os.environ.get("TEMPLATE_API_URL", "http://127.0.0.1:8000")

    api_process = multiprocessing.Process(target=run_api, name="api", daemon=True)
    mcp_process = multiprocessing.Process(target=run_mcp, name="mcp", daemon=True)

    def shutdown(*_: object) -> None:
        api_process.terminate()
        mcp_process.terminate()
        sys.exit(0)

    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)

    print("Starting API server...")
    api_process.start()

    print("Waiting for API to be ready...")
    wait_for_api(f"{api_url}/health")

    print("Starting MCP server...")
    mcp_process.start()

    print("Both servers running. Press Ctrl+C to stop.")
    api_process.join()
    mcp_process.join()


if __name__ == "__main__":
    main()
