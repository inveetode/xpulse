"""Search filters — the heart of the parsing UX."""
from __future__ import annotations

from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, Field, model_validator

Sentiment = Literal["positive", "negative", "neutral", "any"]
ContentType = Literal["text", "photo", "video", "link", "any"]


class SearchFilters(BaseModel):
    """All possible filter dimensions. Most are optional — keep payloads light."""

    # --- text ---
    keywords: List[str] = Field(default_factory=list, description="OR-keywords")
    phrases: List[str] = Field(default_factory=list, description="Exact phrases (quoted in query)")
    exclude: List[str] = Field(default_factory=list, description="Words to exclude")
    regex: Optional[str] = Field(default=None, description="Server-side post-filter regex")

    # --- structured ---
    hashtags: List[str] = Field(default_factory=list)
    mentions: List[str] = Field(default_factory=list)

    # --- locale ---
    lang: Optional[str] = Field(default=None, examples=["en", "ru"])
    location: Optional[str] = None

    # --- engagement thresholds ---
    min_likes: int = 0
    min_retweets: int = 0
    min_replies: int = 0
    min_views: int = 0

    # --- dates ---
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None

    # --- author criteria ---
    verified_only: bool = False
    min_followers: int = 0
    bio_contains: Optional[str] = None

    # --- content ---
    content_type: ContentType = "any"

    # --- AI ---
    sentiment: Sentiment = "any"
    topic: Optional[str] = None
    ai_classify: bool = False
    min_relevance: float = Field(default=0.0, ge=0.0, le=1.0)

    # --- meta ---
    max_results: int = Field(default=200, ge=1, le=10_000)
    source: Literal["api", "scrape", "auto"] = "auto"

    @model_validator(mode="after")
    def _ensure_query_present(self) -> "SearchFilters":
        if not any([
            self.keywords, self.phrases, self.hashtags, self.mentions,
            self.bio_contains, self.regex
        ]):
            raise ValueError(
                "Provide at least one of: keywords, phrases, hashtags, mentions, bio_contains, regex"
            )
        return self

    def to_x_query(self) -> str:
        """Build the X-API v2 search operator string."""
        parts: List[str] = []
        if self.keywords:
            parts.append("(" + " OR ".join(self.keywords) + ")")
        for ph in self.phrases:
            parts.append(f'"{ph}"')
        for tag in self.hashtags:
            parts.append(f"#{tag.lstrip('#')}")
        for m in self.mentions:
            parts.append(f"@{m.lstrip('@')}")
        for ex in self.exclude:
            parts.append(f"-{ex}")
        if self.lang:
            parts.append(f"lang:{self.lang}")
        if self.verified_only:
            parts.append("is:verified")
        if self.min_likes:
            parts.append(f"min_faves:{self.min_likes}")
        if self.min_retweets:
            parts.append(f"min_retweets:{self.min_retweets}")
        if self.min_replies:
            parts.append(f"min_replies:{self.min_replies}")
        if self.content_type == "photo":
            parts.append("has:images")
        elif self.content_type == "video":
            parts.append("has:videos")
        elif self.content_type == "link":
            parts.append("has:links")
        return " ".join(parts).strip()
