"""X (Twitter) data source — official API v2 first, snscrape fallback.

The result of any fetch is a list of `RawPost` dicts in a unified schema, regardless of
which underlying source produced them. Higher layers (parser, AI, DB) treat the
result identically.
"""
from __future__ import annotations

import asyncio
import re
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any, AsyncIterator, Dict, List, Optional

import httpx
from loguru import logger
from tenacity import (
    AsyncRetrying,
    RetryError,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.config import settings
from app.schemas.filters import SearchFilters
from app.services.rate_limiter import RateLimiter

X_API_BASE = "https://api.twitter.com/2"

_URL_RE = re.compile(r"https?://\S+", re.IGNORECASE)
_HASHTAG_RE = re.compile(r"(?:^|\s)#(\w+)", re.UNICODE)
_MENTION_RE = re.compile(r"(?:^|\s)@([A-Za-z0-9_]{1,15})")


@dataclass
class RawPost:
    """Unified post schema used by all sources."""
    x_post_id: str
    text: str
    lang: Optional[str]
    url: Optional[str]
    created_at: datetime
    likes: int = 0
    retweets: int = 0
    replies: int = 0
    quotes: int = 0
    views: int = 0
    bookmarks: int = 0
    hashtags: List[str] = field(default_factory=list)
    mentions: List[str] = field(default_factory=list)
    links: List[str] = field(default_factory=list)
    media: List[Dict[str, Any]] = field(default_factory=list)
    is_retweet: bool = False
    is_reply: bool = False
    has_media: bool = False
    source: str = "api"

    # Author snapshot
    author_id: Optional[str] = None
    author_username: Optional[str] = None
    author_display_name: Optional[str] = None
    author_avatar: Optional[str] = None
    author_bio: Optional[str] = None
    author_verified: bool = False
    author_followers: int = 0
    author_following: int = 0
    author_tweets: int = 0
    author_location: Optional[str] = None
    author_created_at: Optional[datetime] = None

    def to_dict(self) -> dict:
        d = asdict(self)
        d["created_at"] = self.created_at.isoformat()
        if self.author_created_at:
            d["author_created_at"] = self.author_created_at.isoformat()
        return d


# =============================================================================
#  X API v2 client
# =============================================================================

class XApiClient:
    """Minimal async client for X API v2 search endpoints."""

    def __init__(self, bearer_token: Optional[str] = None) -> None:
        self.bearer = bearer_token or settings.X_BEARER_TOKEN
        self._limiter = RateLimiter()
        # X API v2 recent-search: 450 req / 15 min => 30 req/min, we use safety margin
        self._limiter.register("search", per_minute=int(30 * settings.X_RATE_SAFETY))

    @property
    def is_configured(self) -> bool:
        return bool(self.bearer)

    def _headers(self) -> dict:
        return {"Authorization": f"Bearer {self.bearer}", "User-Agent": "XPulse/0.1"}

    async def search_recent(
        self,
        filters: SearchFilters,
        *,
        max_results: Optional[int] = None,
    ) -> AsyncIterator[RawPost]:
        """Yield RawPost objects matching `filters` from the recent-search endpoint."""
        if not self.is_configured:
            raise RuntimeError("X API bearer token is not configured.")

        query = filters.to_x_query()
        if not query:
            raise ValueError("Empty X query — provide at least one keyword/phrase/hashtag.")

        target = min(max_results or filters.max_results, 10_000)
        url = f"{X_API_BASE}/tweets/search/recent"
        params: dict[str, Any] = {
            "query": query,
            "max_results": min(100, target),
            "tweet.fields": ",".join([
                "created_at", "public_metrics", "entities", "lang", "author_id",
                "in_reply_to_user_id", "referenced_tweets", "attachments", "geo",
            ]),
            "expansions": "author_id,attachments.media_keys",
            "user.fields": ",".join([
                "id", "username", "name", "profile_image_url", "description",
                "verified", "public_metrics", "location", "created_at",
            ]),
            "media.fields": "type,url,preview_image_url,duration_ms,height,width",
        }
        if filters.date_from:
            params["start_time"] = filters.date_from.astimezone(timezone.utc).isoformat()
        if filters.date_to:
            params["end_time"] = filters.date_to.astimezone(timezone.utc).isoformat()

        async with httpx.AsyncClient(timeout=30.0) as cli:
            yielded = 0
            next_token: Optional[str] = None
            while yielded < target:
                if next_token:
                    params["next_token"] = next_token
                await self._limiter.acquire("search")
                try:
                    async for attempt in AsyncRetrying(
                        stop=stop_after_attempt(4),
                        wait=wait_exponential(multiplier=1.0, min=1, max=15),
                        retry=retry_if_exception_type(
                            (httpx.HTTPStatusError, httpx.TransportError)
                        ),
                        reraise=True,
                    ):
                        with attempt:
                            r = await cli.get(url, params=params, headers=self._headers())
                            if r.status_code == 429:
                                # Rate-limited — wait for X-Rate-Limit-Reset
                                reset = int(r.headers.get("x-rate-limit-reset", "0"))
                                wait = max(5, reset - int(datetime.now(tz=timezone.utc).timestamp()))
                                logger.warning(f"X API 429, sleeping {wait}s")
                                await asyncio.sleep(min(wait, 60))
                                r.raise_for_status()
                            r.raise_for_status()
                            data = r.json()
                except RetryError as e:
                    logger.error(f"X API failed after retries: {e}")
                    return

                users_idx = {u["id"]: u for u in data.get("includes", {}).get("users", [])}
                media_idx = {m["media_key"]: m for m in data.get("includes", {}).get("media", [])}

                for tw in data.get("data", []):
                    post = self._parse_tweet(tw, users_idx, media_idx)
                    if post:
                        yielded += 1
                        yield post
                        if yielded >= target:
                            return

                next_token = data.get("meta", {}).get("next_token")
                if not next_token:
                    return

    # ----- parsing helpers -----

    @staticmethod
    def _parse_tweet(
        tw: dict, users_idx: dict, media_idx: dict
    ) -> Optional[RawPost]:
        try:
            metrics = tw.get("public_metrics", {}) or {}
            entities = tw.get("entities", {}) or {}
            author = users_idx.get(tw.get("author_id"), {})
            author_metrics = (author.get("public_metrics") or {}) if author else {}

            hashtags = [h["tag"] for h in entities.get("hashtags", [])]
            mentions = [m["username"] for m in entities.get("mentions", [])]
            links = [u["expanded_url"] for u in entities.get("urls", []) if u.get("expanded_url")]
            media_keys = (tw.get("attachments", {}) or {}).get("media_keys", [])
            media_objs = [media_idx[k] for k in media_keys if k in media_idx]

            referenced = tw.get("referenced_tweets") or []
            is_retweet = any(r.get("type") == "retweeted" for r in referenced)
            is_reply = bool(tw.get("in_reply_to_user_id"))

            return RawPost(
                x_post_id=tw["id"],
                text=tw.get("text", ""),
                lang=tw.get("lang"),
                url=f"https://x.com/{author.get('username', 'i')}/status/{tw['id']}",
                created_at=datetime.fromisoformat(tw["created_at"].replace("Z", "+00:00")),
                likes=metrics.get("like_count", 0),
                retweets=metrics.get("retweet_count", 0),
                replies=metrics.get("reply_count", 0),
                quotes=metrics.get("quote_count", 0),
                views=metrics.get("impression_count", 0),
                bookmarks=metrics.get("bookmark_count", 0),
                hashtags=hashtags,
                mentions=mentions,
                links=links,
                media=[
                    {
                        "type": m.get("type"),
                        "url": m.get("url") or m.get("preview_image_url"),
                        "preview": m.get("preview_image_url"),
                        "width": m.get("width"),
                        "height": m.get("height"),
                        "duration_ms": m.get("duration_ms"),
                    }
                    for m in media_objs
                ],
                is_retweet=is_retweet,
                is_reply=is_reply,
                has_media=bool(media_objs),
                source="api",
                author_id=author.get("id"),
                author_username=author.get("username"),
                author_display_name=author.get("name"),
                author_avatar=author.get("profile_image_url"),
                author_bio=author.get("description"),
                author_verified=bool(author.get("verified")),
                author_followers=author_metrics.get("followers_count", 0),
                author_following=author_metrics.get("following_count", 0),
                author_tweets=author_metrics.get("tweet_count", 0),
                author_location=author.get("location"),
                author_created_at=(
                    datetime.fromisoformat(author["created_at"].replace("Z", "+00:00"))
                    if author.get("created_at") else None
                ),
            )
        except Exception as e:
            logger.warning(f"Failed to parse tweet: {e}")
            return None


# =============================================================================
#  snscrape fallback
# =============================================================================

class XScrapeClient:
    """Subprocess-based fallback using snscrape (no API key required).

    snscrape is sync — we run it via asyncio.to_thread to avoid blocking the loop.
    """

    async def search_recent(
        self,
        filters: SearchFilters,
        *,
        max_results: Optional[int] = None,
    ) -> AsyncIterator[RawPost]:
        target = min(max_results or filters.max_results, 5_000)
        query = filters.to_x_query()
        if filters.date_from:
            query += f" since:{filters.date_from.date().isoformat()}"
        if filters.date_to:
            query += f" until:{filters.date_to.date().isoformat()}"

        def _iter():
            import snscrape.modules.twitter as sntwitter
            for i, tw in enumerate(sntwitter.TwitterSearchScraper(query).get_items()):
                if i >= target:
                    break
                yield tw

        try:
            items = await asyncio.to_thread(lambda: list(_iter()))
        except Exception as e:
            logger.error(f"snscrape failed: {e}")
            return

        for tw in items:
            try:
                user = tw.user
                yield RawPost(
                    x_post_id=str(tw.id),
                    text=tw.rawContent,
                    lang=tw.lang,
                    url=tw.url,
                    created_at=tw.date,
                    likes=tw.likeCount or 0,
                    retweets=tw.retweetCount or 0,
                    replies=tw.replyCount or 0,
                    quotes=tw.quoteCount or 0,
                    views=tw.viewCount or 0,
                    hashtags=list(tw.hashtags or []),
                    mentions=[m.username for m in (tw.mentionedUsers or [])],
                    links=[l for l in _URL_RE.findall(tw.rawContent or "")],
                    media=[
                        {"type": getattr(m, "_type", "photo"), "url": getattr(m, "fullUrl", None) or getattr(m, "url", None)}
                        for m in (tw.media or [])
                    ],
                    is_reply=bool(getattr(tw, "inReplyToTweetId", None)),
                    has_media=bool(tw.media),
                    source="scrape",
                    author_id=str(user.id) if user else None,
                    author_username=user.username if user else None,
                    author_display_name=getattr(user, "displayname", None),
                    author_avatar=getattr(user, "profileImageUrl", None),
                    author_bio=getattr(user, "description", None),
                    author_verified=bool(getattr(user, "verified", False)),
                    author_followers=getattr(user, "followersCount", 0) or 0,
                    author_following=getattr(user, "friendsCount", 0) or 0,
                    author_tweets=getattr(user, "statusesCount", 0) or 0,
                    author_location=getattr(user, "location", None),
                    author_created_at=getattr(user, "created", None),
                )
            except Exception as e:
                logger.warning(f"snscrape parse error: {e}")


# =============================================================================
#  Facade
# =============================================================================

class XSource:
    """Picks API or scrape based on `filters.source` and global config."""

    def __init__(self) -> None:
        self.api = XApiClient()
        self.scrape = XScrapeClient()

    async def search(self, filters: SearchFilters) -> AsyncIterator[RawPost]:
        mode = filters.source
        if mode == "auto":
            mode = settings.X_SOURCE_MODE

        if mode in ("api", "hybrid") and self.api.is_configured:
            try:
                async for p in self.api.search_recent(filters):
                    yield p
                return
            except Exception as e:
                logger.warning(f"X API failed, falling back to scrape: {e}")
                if mode != "hybrid":
                    return

        async for p in self.scrape.search_recent(filters):
            yield p


x_source = XSource()
