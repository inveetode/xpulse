"""Normalize Xquik tweet exports for XPulse sync."""
from __future__ import annotations

from hashlib import sha1
from typing import Any


ID_FIELDS = ("id", "tweet_id", "tweetId", "x_post_id", "url")
TEXT_FIELDS = ("text", "full_text", "content", "tweet_text")
DATE_FIELDS = ("created_at", "createdAt", "date", "timestamp")
LIKE_FIELDS = ("likes", "like_count", "favorite_count", "favorites")
RETWEET_FIELDS = ("retweets", "retweet_count", "reposts", "shares")
REPLY_FIELDS = ("replies", "reply_count", "comments")


def _first_present(row: dict[str, Any], fields: tuple[str, ...]) -> Any | None:
    for field in fields:
        value = row.get(field)
        if value is not None and str(value).strip():
            return value
    return None


def _coerce_int(value: Any | None) -> int:
    if value is None or value == "":
        return 0
    try:
        return int(float(str(value).replace(",", "")))
    except (TypeError, ValueError):
        return 0


def _fallback_id(text: str, index: int) -> str:
    digest = sha1(f"{index}:{text}".encode("utf-8")).hexdigest()[:16]
    return f"xquik-{digest}"


def normalize_xquik_tweet_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    tweets: list[dict[str, Any]] = []
    for index, row in enumerate(rows):
        text = _first_present(row, TEXT_FIELDS)
        if text is None:
            continue

        clean_text = str(text).strip()
        if not clean_text:
            continue

        tweet_id = _first_present(row, ID_FIELDS)
        tweets.append(
            {
                "id": str(tweet_id) if tweet_id is not None else _fallback_id(clean_text, index),
                "text": clean_text,
                "created_at": _first_present(row, DATE_FIELDS),
                "likes": _coerce_int(_first_present(row, LIKE_FIELDS)),
                "retweets": _coerce_int(_first_present(row, RETWEET_FIELDS)),
                "replies": _coerce_int(_first_present(row, REPLY_FIELDS)),
            }
        )
    return tweets
