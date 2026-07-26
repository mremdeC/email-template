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


def test_render_email_template_with_articles() -> None:
    from template.engine import EmailTemplateEngine

    engine = EmailTemplateEngine()
    html = engine.render(
        "email.html.j2",
        {
            "digest_title": "Daily Executive Digest",
            "show_external_warning": True,
            "mentions_title": "Top Mentions",
            "footer_text": "This is an automated email. Please do not reply.",
            "key_metrics": [
                {"label": "sentiment", "value": "neutral"},
                {"label": "impressions", "value": "0"},
                {"label": "reach", "value": "40,455"},
            ],
            "articles": [
                {
                    "headline": "Markets Rally on Tech Earnings",
                    "url": "https://example.com/markets",
                    "text": "Stocks climbed sharply today as tech companies reported strong quarterly results.",
                    "date": "02/07/2026",
                    "source_name": "Finance Daily",
                    "sentiment": "positive",
                    "impressions": "15000",
                    "reach": "100000",
                    "impact": "45.2",
                    "engagement": "1200",
                },
                {
                    "headline": "Storm Warning Issued for Coast",
                    "url": "https://example.com/storm",
                    "text": "Authorities urge residents to prepare for the approaching hurricane.",
                    "date": "01/07/2026",
                    "source_name": "Weather Center",
                    "sentiment": "negative",
                    "impressions": "8000",
                    "reach": "50000",
                    "impact": "78.1",
                    "engagement": "3400",
                },
                {
                    "headline": "New Park Opens Downtown",
                    "url": "https://example.com/park",
                    "text": "The city inaugurated a new green space in the downtown area.",
                    "date": "30/06/2026",
                    "source_name": "Local News",
                    "sentiment": "neutral",
                    "impressions": "3000",
                    "reach": "15000",
                    "impact": "12.0",
                    "engagement": "200",
                },
            ],
        },
    )
    assert "Daily Executive Digest" in html
    assert "Top Mentions" in html
    assert "Markets Rally on Tech Earnings" in html
    assert "Storm Warning Issued for Coast" in html
    assert "New Park Opens Downtown" in html
    assert "Finance Daily" in html
    assert "Weather Center" in html
    assert "Local News" in html
    assert "positive" in html
    assert "negative" in html
    assert "neutral" in html
    assert "sentiment: positive" in html
    assert "sentiment: negative" in html
    assert "sentiment: neutral" in html
    assert "impressions: 15000" in html
    assert "reach: 100000" in html
    assert "impact: 45.2" in html
    assert "engagement: 1200" in html
    assert "EXTERNAL MESSAGE" in html
    assert "This is an automated email" in html
    assert "https://example.com/markets" in html
    assert "https://example.com/storm" in html


def test_render_email_template_no_external_warning() -> None:
    from template.engine import EmailTemplateEngine

    engine = EmailTemplateEngine()
    html = engine.render(
        "email.html.j2",
        {
            "digest_title": "Digest",
            "show_external_warning": False,
            "articles": [],
            "footer_text": "Footer",
        },
    )
    assert "Digest" in html
    assert "EXTERNAL MESSAGE" not in html
    assert "No mentions for today" in html
