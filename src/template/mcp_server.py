import os
from typing import Any

import httpx
from mcp.server.fastmcp import FastMCP

API_BASE_URL = os.environ.get("TEMPLATE_API_URL", "http://127.0.0.1:8000")

mcp = FastMCP("email-template-engine")


@mcp.tool()
def list_templates() -> str:
    """List all available email templates."""
    try:
        resp = httpx.get(f"{API_BASE_URL}/templates", timeout=10)
        resp.raise_for_status()
        data = resp.json()
        templates = data.get("templates", [])
        if not templates:
            return "No templates found."
        return "Available templates:\n" + "\n".join(f"  - {t}" for t in templates)
    except httpx.RequestError as e:
        return f"Error contacting API: {e}"


@mcp.tool()
def render_template(template_name: str, variables: dict[str, Any] | None = None) -> str:
    """Render an email template with the given variables.

    Args:
        template_name: Name of the template file (e.g. 'welcome.html.j2')
        variables: Dictionary of variables to pass to the template
    """
    try:
        resp = httpx.post(
            f"{API_BASE_URL}/render",
            json={"template_name": template_name, "variables": variables or {}},
            timeout=10,
        )
        resp.raise_for_status()
        data = resp.json()
        return data.get("html", "")
    except httpx.RequestError as e:
        return f"Error contacting API: {e}"
    except httpx.HTTPStatusError as e:
        return f"Template error: {e.response.text}"


def run() -> None:
    mcp.run()


if __name__ == "__main__":
    run()
