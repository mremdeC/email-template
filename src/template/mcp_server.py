import os
import json
from pathlib import Path

import httpx
from mcp.server.fastmcp import FastMCP
from template.engine import EmailTemplateEngine

API_BASE_URL = os.environ.get("TEMPLATE_API_URL", "http://127.0.0.1:8000")

mcp = FastMCP("template-generator")


@mcp.tool()
def list_templates() -> str:
    """List all available email templates."""
    # If API is local, bypass HTTP to avoid single-thread deadlocks and boost performance
    if API_BASE_URL in ("http://127.0.0.1:8000", "http://localhost:8000", "http://api:8000"):
        try:
            engine = EmailTemplateEngine()
            templates = engine.list_templates()
            if not templates:
                return "No templates found."
            return "Available templates:\n" + "\n".join(f"  - {t}" for t in templates)
        except Exception as e:
            return f"Error listing templates locally: {e}"

    # Fallback to HTTP for remote servers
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
def render_template(template_name: str) -> str:
    """Render an email template with its JSON data.

    Args:
        template_name: Name of the template file (e.g. 'email_digest.html')
    """
    # If API is local, bypass HTTP to avoid single-thread deadlocks and boost performance
    if API_BASE_URL in ("http://127.0.0.1:8000", "http://localhost:8000", "http://api:8000"):
        try:
            # Resolve data file corresponding to the template (e.g., data/email_digest.json)
            base_name = Path(template_name).stem
            data_file = Path(__file__).resolve().parent.parent.parent / "data" / f"{base_name}.json"
            variables = {}
            if data_file.exists():
                with open(data_file, "r", encoding="utf-8") as f:
                    variables = json.load(f)

            engine = EmailTemplateEngine()
            return engine.render(template_name, variables)
        except Exception as e:
            return f"Error rendering template locally: {e}"

    # Fallback to HTTP for remote servers
    try:
        resp = httpx.post(
            f"{API_BASE_URL}/render",
            json={"template_name": template_name},
            timeout=10,
        )
        resp.raise_for_status()
        return resp.text
    except httpx.RequestError as e:
        return f"Error contacting API: {e}"
    except httpx.HTTPStatusError as e:
        return f"Template error: {e.response.text}"


def run() -> None:
    mcp.run()


if __name__ == "__main__":
    run()
