import json
from pathlib import Path
from typing import Any


class CitationParams:
    """Parameters for a citation link."""

    def __init__(self, data: dict[str, Any]) -> None:
        self._data = data

    @property
    def timezone(self) -> str:
        return self._data.get("timezone", "")

    @timezone.setter
    def timezone(self, value: str) -> None:
        self._data["timezone"] = value

    @property
    def query_id(self) -> list[int]:
        return self._data.get("queryId", [])

    @query_id.setter
    def query_id(self, value: list[int]) -> None:
        self._data["queryId"] = value

    @property
    def start_date(self) -> str:
        return self._data.get("startDate", "")

    @start_date.setter
    def start_date(self, value: str) -> None:
        self._data["startDate"] = value

    @property
    def end_date(self) -> str:
        return self._data.get("endDate", "")

    @end_date.setter
    def end_date(self, value: str) -> None:
        self._data["endDate"] = value

    @property
    def page_size(self) -> int:
        return self._data.get("pageSize", 100)

    @page_size.setter
    def page_size(self, value: int) -> None:
        self._data["pageSize"] = value

    @property
    def page(self) -> int:
        return self._data.get("page", 0)

    @page.setter
    def page(self, value: int) -> None:
        self._data["page"] = value

    @property
    def order_by(self) -> str:
        return self._data.get("orderBy", "")

    @order_by.setter
    def order_by(self, value: str) -> None:
        self._data["orderBy"] = value

    @property
    def order_direction(self) -> str:
        return self._data.get("orderDirection", "")

    @order_direction.setter
    def order_direction(self, value: str) -> None:
        self._data["orderDirection"] = value

    @property
    def sentiment(self) -> str | None:
        return self._data.get("sentiment")

    @sentiment.setter
    def sentiment(self, value: str | None) -> None:
        if value is None:
            self._data.pop("sentiment", None)
        else:
            self._data["sentiment"] = value

    @property
    def search(self) -> str | None:
        return self._data.get("search")

    @search.setter
    def search(self, value: str | None) -> None:
        if value is None:
            self._data.pop("search", None)
        else:
            self._data["search"] = value

    @property
    def mention_id(self) -> str | None:
        return self._data.get("mentionId")

    @mention_id.setter
    def mention_id(self, value: str | None) -> None:
        if value is None:
            self._data.pop("mentionId", None)
        else:
            self._data["mentionId"] = value

    @property
    def react_score_harmful(self) -> str | None:
        return self._data.get("reactScoreHarmful")

    @react_score_harmful.setter
    def react_score_harmful(self, value: str | None) -> None:
        if value is None:
            self._data.pop("reactScoreHarmful", None)
        else:
            self._data["reactScoreHarmful"] = value

    @property
    def react_score_emotionality(self) -> str | None:
        return self._data.get("reactScoreEmotionality")

    @react_score_emotionality.setter
    def react_score_emotionality(self, value: str | None) -> None:
        if value is None:
            self._data.pop("reactScoreEmotionality", None)
        else:
            self._data["reactScoreEmotionality"] = value

    @property
    def include_react_score(self) -> bool:
        return self._data.get("includeReactScore", False)

    @include_react_score.setter
    def include_react_score(self, value: bool) -> None:
        self._data["includeReactScore"] = value

    @property
    def emotion(self) -> str | None:
        return self._data.get("emotion")

    @emotion.setter
    def emotion(self, value: str | None) -> None:
        if value is None:
            self._data.pop("emotion", None)
        else:
            self._data["emotion"] = value

    def to_dict(self) -> dict[str, Any]:
        return self._data.copy()


class Citation:
    """A single citation entry."""

    def __init__(self, citation_id: str, data: dict[str, Any]) -> None:
        self._citation_id = citation_id
        self._data = data

    @property
    def citation_id(self) -> str:
        return self._citation_id

    @property
    def params(self) -> CitationParams:
        return CitationParams(self._data.get("params", {}))

    @params.setter
    def params(self, value: CitationParams) -> None:
        self._data["params"] = value.to_dict()

    @property
    def url(self) -> str | None:
        return self._data.get("url")

    @url.setter
    def url(self, value: str | None) -> None:
        if value is None:
            self._data.pop("url", None)
        else:
            self._data["url"] = value

    @property
    def is_single_mention(self) -> bool:
        return self._data.get("isSingleMention", False)

    @is_single_mention.setter
    def is_single_mention(self, value: bool) -> None:
        self._data["isSingleMention"] = value

    def to_dict(self) -> dict[str, Any]:
        return self._data.copy()


class EmailDigestSummary:
    """Parser and data class for email digest JSON."""

    def __init__(self, file_path: str | Path | None = None) -> None:
        self._content: str = ""
        self._content_with_links: str = ""
        self._citations: dict[str, Citation] = {}

        if file_path is not None:
            self.load(file_path)

    def load(self, file_path: str | Path) -> None:
        """Load and parse the JSON file."""
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"File not found: {path}")

        with open(path, encoding="utf-8") as f:
            data = json.load(f)

        self._content = data.get("content", "")
        self._content_with_links = data.get("contentWithLinks", "")

        citations_map = data.get("citationsMap", {})
        self._citations = {
            cid: Citation(cid, cdata) for cid, cdata in citations_map.items()
        }

    def save(self, file_path: str | Path) -> None:
        """Save the current state to a JSON file."""
        path = Path(file_path)
        data = {
            "content": self._content,
            "contentWithLinks": self._content_with_links,
            "citationsMap": {cid: c.to_dict() for cid, c in self._citations.items()},
        }
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4, ensure_ascii=False)

    @property
    def content(self) -> str:
        return self._content

    @content.setter
    def content(self, value: str) -> None:
        self._content = value

    @property
    def content_with_links(self) -> str:
        return self._content_with_links

    @content_with_links.setter
    def content_with_links(self, value: str) -> None:
        self._content_with_links = value

    @property
    def citations(self) -> dict[str, Citation]:
        return self._citations.copy()

    def get_citation(self, citation_id: str) -> Citation | None:
        """Get a citation by its ID."""
        return self._citations.get(citation_id)

    def add_citation(self, citation_id: str, data: dict[str, Any]) -> Citation:
        """Add a new citation."""
        citation = Citation(citation_id, data)
        self._citations[citation_id] = citation
        return citation

    def remove_citation(self, citation_id: str) -> bool:
        """Remove a citation by its ID."""
        if citation_id in self._citations:
            del self._citations[citation_id]
            return True
        return False

    @property
    def citation_count(self) -> int:
        return len(self._citations)

    def get_single_mentions(self) -> list[Citation]:
        """Get all citations that are single mentions."""
        return [c for c in self._citations.values() if c.is_single_mention]

    def get_citations_by_sentiment(self, sentiment: str) -> list[Citation]:
        """Get all citations with a specific sentiment."""
        return [
            c for c in self._citations.values()
            if c.params.sentiment == sentiment
        ]

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary format."""
        return {
            "content": self._content,
            "contentWithLinks": self._content_with_links,
            "citationsMap": {cid: c.to_dict() for cid, c in self._citations.items()},
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "EmailDigestSummary":
        """Create an instance from a dictionary."""
        instance = cls()
        instance._content = data.get("content", "")
        instance._content_with_links = data.get("contentWithLinks", "")

        citations_map = data.get("citationsMap", {})
        instance._citations = {
            cid: Citation(cid, cdata) for cid, cdata in citations_map.items()
        }
        return instance