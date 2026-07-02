from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from template.api import app
from template.engine import EmailTemplateEngine


@pytest.fixture(autouse=True)
def _engine_templates(tmp_path: Path) -> None:
    engine = EmailTemplateEngine(template_dir=str(tmp_path))
    (tmp_path / "hello.html.j2").write_text("<p>Hello {{ name }}!</p>")
    (tmp_path / "empty.html.j2").write_text("<p>no vars</p>")

    # Override the global engine in the API module
    import template.api

    template.api.engine = engine
    yield


client = TestClient(app)


class TestListTemplates:
    def test_empty_no_templates(self, tmp_path: Path) -> None:
        import template.api

        empty_dir = tmp_path / "empty"
        empty_dir.mkdir()
        template.api.engine = EmailTemplateEngine(template_dir=str(empty_dir))
        resp = client.get("/templates")
        assert resp.status_code == 200
        assert resp.json() == {"templates": []}

    def test_returns_templates(self) -> None:
        resp = client.get("/templates")
        assert resp.status_code == 200
        data = resp.json()
        assert "templates" in data
        assert "hello.html.j2" in data["templates"]


class TestRenderTemplate:
    def test_render(self) -> None:
        resp = client.post(
            "/render",
            json={"template_name": "hello.html.j2", "variables": {"name": "Alice"}},
        )
        assert resp.status_code == 200
        assert resp.json() == {"html": "<p>Hello Alice!</p>"}

    def test_render_no_variables(self) -> None:
        resp = client.post(
            "/render",
            json={"template_name": "empty.html.j2"},
        )
        assert resp.status_code == 200
        assert resp.json() == {"html": "<p>no vars</p>"}

    def test_render_missing_template(self) -> None:
        resp = client.post(
            "/render",
            json={"template_name": "nope.html.j2"},
        )
        assert resp.status_code == 400

    def test_render_invalid_body(self) -> None:
        resp = client.post("/render", json={})
        assert resp.status_code == 422


class TestPreviewGet:
    def test_preview(self) -> None:
        resp = client.get("/preview/hello.html.j2?name=Alice")
        assert resp.status_code == 200
        assert resp.text == "<p>Hello Alice!</p>"
        assert resp.headers["content-type"] == "text/html; charset=utf-8"

    def test_preview_no_variables(self) -> None:
        resp = client.get("/preview/empty.html.j2")
        assert resp.status_code == 200
        assert resp.text == "<p>no vars</p>"

    def test_preview_missing_template(self) -> None:
        resp = client.get("/preview/nope.html.j2")
        assert resp.status_code == 400


class TestPreviewPost:
    def test_preview(self) -> None:
        resp = client.post(
            "/preview",
            json={"template_name": "hello.html.j2", "variables": {"name": "Bob"}},
        )
        assert resp.status_code == 200
        assert resp.text == "<p>Hello Bob!</p>"
        assert resp.headers["content-type"] == "text/html; charset=utf-8"

    def test_preview_no_variables(self) -> None:
        resp = client.post(
            "/preview",
            json={"template_name": "empty.html.j2"},
        )
        assert resp.status_code == 200
        assert resp.text == "<p>no vars</p>"

    def test_preview_missing_template(self) -> None:
        resp = client.post(
            "/preview",
            json={"template_name": "nope.html.j2"},
        )
        assert resp.status_code == 400


class TestHealth:
    def test_health(self) -> None:
        resp = client.get("/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "healthy"
        assert data["version"] == "0.1.0"
        assert "uptime_seconds" in data
        assert data["templates_available"] == 2


class TestMetrics:
    def test_metrics_endpoint(self) -> None:
        resp = client.get("/metrics")
        assert resp.status_code == 200
        body = resp.text

        assert "prometheus" in body.lower() or "# HELP" in body

    def test_render_updates_metrics(self) -> None:
        render_resp = client.post(
            "/render",
            json={"template_name": "hello.html.j2", "variables": {"name": "Metric"}},
        )
        assert render_resp.status_code == 200

        resp = client.get("/metrics")
        assert resp.status_code == 200
        assert 'template_renders_total' in resp.text
        assert 'template_render_duration_seconds' in resp.text
