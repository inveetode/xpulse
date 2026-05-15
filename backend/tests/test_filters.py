"""Smoke tests for SearchFilters → X query builder."""
from __future__ import annotations

from app.schemas.filters import SearchFilters


def test_basic_keyword_query():
    f = SearchFilters(keywords=["openai", "anthropic"])
    q = f.to_x_query()
    assert "openai" in q and "anthropic" in q
    assert " OR " in q


def test_combined_filters():
    f = SearchFilters(
        keywords=["llm"],
        phrases=["large language model"],
        hashtags=["ai"],
        exclude=["job"],
        lang="en",
        min_likes=100,
        verified_only=True,
        content_type="photo",
    )
    q = f.to_x_query()
    assert '"large language model"' in q
    assert "#ai" in q
    assert "-job" in q
    assert "lang:en" in q
    assert "min_faves:100" in q
    assert "is:verified" in q
    assert "has:images" in q


def test_empty_query_rejected():
    import pytest
    with pytest.raises(ValueError):
        SearchFilters()
