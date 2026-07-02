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


def test_render_digest_with_articles(engine: EmailTemplateEngine, tmp_path: Path) -> None:
    (tmp_path / "digest.html.j2").write_text(
        """{% for article in articles %}
<h2>{{ article.headline }}</h2>
<p>{{ article.text }}</p>
<p>{{ article.date }} | {{ article.source_name }} | {{ article.sentiment }}</p>
{% endfor %}"""
    )
    html = engine.render(
        "digest.html.j2",
        {
            "articles": [
                {
                    "headline": "Markets Rally",
                    "text": "Stocks climbed today.",
                    "date": "2026-07-02",
                    "source_name": "Finance Daily",
                    "sentiment": "positive",
                },
                {
                    "headline": "Storm Warning",
                    "text": "Hurricane approaching coast.",
                    "date": "2026-07-01",
                    "source_name": "Weather Center",
                    "sentiment": "negative",
                },
                {
                    "headline": "New Park Opens",
                    "text": "City inaugurated a new park.",
                    "date": "2026-06-30",
                    "source_name": "Local News",
                    "sentiment": "neutral",
                },
            ],
        },
    )
    assert "Markets Rally" in html
    assert "Storm Warning" in html
    assert "New Park Opens" in html
    assert "Finance Daily" in html
    assert "Weather Center" in html
    assert "Local News" in html
    assert "positive" in html
    assert "negative" in html
    assert "neutral" in html


def test_render_digest_empty(engine: EmailTemplateEngine, tmp_path: Path) -> None:
    (tmp_path / "digest.html.j2").write_text(
        "{% if articles|length == 0 %}No articles{% endif %}"
    )
    html = engine.render("digest.html.j2", {"articles": []})
    assert "No articles" in html


def test_render_digest_renders_template_file() -> None:
    from template.engine import EmailTemplateEngine

    engine = EmailTemplateEngine()
    html = engine.render(
        "digest.html.j2",
        {
            "newsletter_title": "Test Digest",
            "date": "2026-07-02",
            "sender": "News Team",
            "articles": [
                {
                    "headline": "Market Rally",
                    "text": "Markets up.",
                    "date": "2026-07-02",
                    "source_name": "Finance Daily",
                    "sentiment": "positive",
                },
                {
                    "headline": "Storm Alert",
                    "text": "Storm coming.",
                    "date": "2026-07-01",
                    "source_name": "Weather Center",
                    "sentiment": "negative",
                },
            ],
        },
    )
    assert "Market Rally" in html
    assert "Storm Alert" in html
    assert "Positive" in html
    assert "Negative" in html
    assert "Finance Daily" in html
    assert "Weather Center" in html
    assert "Test Digest" in html
    assert "News Team" in html
