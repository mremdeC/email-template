from pathlib import Path

import pytest

from template.engine import EmailTemplateEngine


@pytest.fixture
def engine(tmp_path: Path) -> EmailTemplateEngine:
    return EmailTemplateEngine(template_dir=str(tmp_path))


def test_list_templates_empty(engine: EmailTemplateEngine) -> None:
    assert engine.list_templates() == []


def test_list_templates(engine: EmailTemplateEngine, tmp_path: Path) -> None:
    (tmp_path / "a.html.j2").write_text("<p>a</p>")
    (tmp_path / "b.html.j2").write_text("<p>b</p>")
    assert engine.list_templates() == ["a.html.j2", "b.html.j2"]


def test_render_simple(engine: EmailTemplateEngine, tmp_path: Path) -> None:
    (tmp_path / "test.html.j2").write_text("<p>Hello {{ name }}!</p>")
    html = engine.render("test.html.j2", {"name": "Alice"})
    assert html == "<p>Hello Alice!</p>"


def test_render_no_variables(engine: EmailTemplateEngine, tmp_path: Path) -> None:
    (tmp_path / "static.html.j2").write_text("<p>Static</p>")
    html = engine.render("static.html.j2")
    assert html == "<p>Static</p>"


def test_render_with_for_loop(engine: EmailTemplateEngine, tmp_path: Path) -> None:
    (tmp_path / "list.html.j2").write_text(
        "{% for item in items %}<li>{{ item }}</li>\n{% endfor %}"
    )
    html = engine.render("list.html.j2", {"items": ["a", "b", "c"]})
    assert html == "<li>a</li>\n<li>b</li>\n<li>c</li>\n"


def test_render_missing_template(engine: EmailTemplateEngine) -> None:
    with pytest.raises(Exception):
        engine.render("does_not_exist.html.j2")


def test_autoescape(engine: EmailTemplateEngine, tmp_path: Path) -> None:
    (tmp_path / "escape.html.j2").write_text("<p>{{ content }}</p>")
    html = engine.render("escape.html.j2", {"content": "<script>alert('xss')</script>"})
    assert "&lt;script&gt;" in html
    assert "<script>" not in html
