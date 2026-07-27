import re
from pathlib import Path
from typing import Any

from jinja2 import Environment, FileSystemLoader, select_autoescape


class EmailTemplateEngine:
    def __init__(self, template_dir: str | Path | None = None) -> None:
        if template_dir is None:
            template_dir = Path(__file__).resolve().parent.parent.parent / "templates"
        self.template_dir = Path(template_dir)

        if not self.template_dir.exists():
            self.template_dir.mkdir(parents=True, exist_ok=True)

        self.env = Environment(
            loader=FileSystemLoader(str(self.template_dir)),
            autoescape=select_autoescape(["html", "xml", "j2"]),
        )

    def list_templates(self) -> list[str]:
        return sorted(self.env.list_templates())

    def render(self, template_name: str, variables: dict[str, Any] | None = None) -> str:
        template = self.env.get_template(template_name)
        html = template.render(**(variables or {}))
        lines = html.split("\n")
        return "".join(line.strip() for line in lines if line.strip())
