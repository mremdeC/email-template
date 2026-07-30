import json
from pathlib import Path

from fastapi.testclient import TestClient

from template.api import API_TOKEN, app

client = TestClient(app)

AUTH_HEADER = {"X-Nexus-Token": API_TOKEN}

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

DIGEST_DATA = json.loads((DATA_DIR / "email_digest.json").read_text())


class TestAuth:
    def test_missing_token_returns_401(self) -> None:
        resp = client.get("/templates")
        assert resp.status_code == 401

    def test_invalid_token_returns_401(self) -> None:
        resp = client.get("/templates", headers={"X-Nexus-Token": "wrong"})
        assert resp.status_code == 401

    def test_valid_token_succeeds(self) -> None:
        resp = client.get("/templates", headers=AUTH_HEADER)
        assert resp.status_code == 200

    def test_docs_open_without_token(self) -> None:
        resp = client.get("/docs")
        assert resp.status_code == 200


class TestHealth:
    def test_health_no_token_required(self) -> None:
        resp = client.get("/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "healthy"
        assert data["version"] == "0.1.0"
        assert "uptime_seconds" in data


class TestMetrics:
    def test_metrics_no_token_required(self) -> None:
        resp = client.get("/metrics")
        assert resp.status_code == 200
        assert "prometheus" in resp.text.lower() or "# HELP" in resp.text

    def test_render_updates_metrics(self) -> None:
        client.post(
            "/render",
            json={"template_name": "email_digest.html", "variables": DIGEST_DATA},
            headers=AUTH_HEADER,
        )
        resp = client.get("/metrics")
        assert resp.status_code == 200
        assert "template_renders_total" in resp.text


class TestListTemplates:
    def test_returns_templates(self) -> None:
        resp = client.get("/templates", headers=AUTH_HEADER)
        assert resp.status_code == 200
        data = resp.json()
        assert "templates" in data
        assert "email_digest.html" in data["templates"]


class TestRenderEmailDigest:
    def test_render_returns_html(self) -> None:
        resp = client.post(
            "/render",
            json={"template_name": "email_digest.html", "variables": DIGEST_DATA},
            headers=AUTH_HEADER,
        )
        assert resp.status_code == 200
        assert "text/html" in resp.headers["content-type"]
        assert "<!doctype" in resp.text
        assert len(resp.text) > 0

    def test_render_no_newlines(self) -> None:
        resp = client.post(
            "/render",
            json={"template_name": "email_digest.html", "variables": DIGEST_DATA},
            headers=AUTH_HEADER,
        )
        assert resp.status_code == 200
        assert "\n" not in resp.text

    def test_render_contains_overview_data(self) -> None:
        resp = client.post(
            "/render",
            json={"template_name": "email_digest.html", "variables": DIGEST_DATA},
            headers=AUTH_HEADER,
        )
        assert resp.status_code == 200
        assert "12,480" in resp.text
        assert "3.9M" in resp.text
        assert "+23" in resp.text

    def test_render_contains_trending_topics(self) -> None:
        resp = client.post(
            "/render",
            json={"template_name": "email_digest.html", "variables": DIGEST_DATA},
            headers=AUTH_HEADER,
        )
        assert resp.status_code == 200
        assert "Product reliability" in resp.text
        assert "Support response time" in resp.text
        assert "New feature adoption" in resp.text

    def test_render_contains_sentiment_split(self) -> None:
        resp = client.post(
            "/render",
            json={"template_name": "email_digest.html", "variables": DIGEST_DATA},
            headers=AUTH_HEADER,
        )
        assert resp.status_code == 200
        assert "Positive 70%" in resp.text
        assert "Neutral 18%" in resp.text
        assert "Negative 12%" in resp.text

    def test_render_contains_insights_summary(self) -> None:
        resp = client.post(
            "/render",
            json={"template_name": "email_digest.html", "variables": DIGEST_DATA},
            headers=AUTH_HEADER,
        )
        assert resp.status_code == 200
        assert "BMW" in resp.text

    def test_render_missing_template(self) -> None:
        resp = client.post(
            "/render",
            json={"template_name": "nonexistent.html", "variables": DIGEST_DATA},
            headers=AUTH_HEADER,
        )
        assert resp.status_code == 400

    def test_render_invalid_body(self) -> None:
        resp = client.post("/render", json={}, headers=AUTH_HEADER)
        assert resp.status_code == 422


class TestMcpSSE:
    def test_mcp_sse_endpoint_status(self) -> None:
        # Verify the MCP SSE app is mounted correctly on the FastAPI application
        paths = [route.path for route in app.routes if hasattr(route, "path")]
        assert "/mcp" in paths
