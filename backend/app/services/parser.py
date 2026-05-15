"""Core parsing pipeline: source → filters → AI enrichment → DB → WS broadcast."""
from __future__ import annotations

import re
from datetime import datetime
from typing import Optional

from loguru import logger
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai import sentiment as sentiment_ai
from app.ai import classifier as classifier_ai
from app.ai import embeddings as embeddings_ai
from app.ai import bot_detector
from app.database import db_context
from app.models.author import Author
from app.models.post import Post
from app.models.task import Task, TaskStatus
from app.schemas.filters import SearchFilters
from app.services.x_client import RawPost, x_source
from app.ws.manager import ws_manager


_REDOS_PATTERN = re.compile(
    r"(\(.*[+*]\).*[+*])|(\[.*\].*[+*].*[+*])|(\(.*\|.*\).*[+*])"
)
_MAX_REGEX_LEN = 200


def _safe_regex_match(pattern: str, text: str) -> bool:
    """Return re.search result, rejecting patterns likely to cause ReDoS."""
    if len(pattern) > _MAX_REGEX_LEN:
        logger.warning(f"Regex too long ({len(pattern)} chars), skipping")
        return True
    if _REDOS_PATTERN.search(pattern):
        logger.warning(f"Potentially catastrophic regex rejected: {pattern!r}")
        return True
    try:
        return bool(re.search(pattern, text, flags=re.IGNORECASE | re.MULTILINE))
    except re.error as e:
        logger.warning(f"Bad regex: {e}")
        return True


def _matches_post_filters(p: RawPost, f: SearchFilters) -> bool:
    """Post-fetch filtering — covers things X API can't filter natively."""
    if f.regex:
        if not _safe_regex_match(f.regex, p.text or ""):
            return False

    if f.min_views and p.views < f.min_views:
        return False
    if f.min_followers and (p.author_followers or 0) < f.min_followers:
        return False
    if f.bio_contains:
        bio = (p.author_bio or "").lower()
        if f.bio_contains.lower() not in bio:
            return False
    if f.location:
        loc = (p.author_location or "").lower()
        if f.location.lower() not in loc:
            return False
    return True


def _virality_score(p: RawPost) -> float:
    """Heuristic 0..1 score based on engagement-per-view + raw engagement."""
    views = max(1, p.views)
    eng = p.likes + 2 * p.retweets + 1.5 * p.replies + 0.5 * p.quotes
    ratio = eng / views
    raw = min(1.0, eng / 10_000.0)
    return min(1.0, 0.6 * ratio + 0.4 * raw)


async def _upsert_author(db: AsyncSession, p: RawPost) -> Optional[Author]:
    if not p.author_id:
        return None
    result = await db.execute(select(Author).where(Author.x_user_id == p.author_id))
    author = result.scalar_one_or_none()
    if author is None:
        author = Author(x_user_id=p.author_id)
        db.add(author)
    author.username = p.author_username or author.username or "unknown"
    author.display_name = p.author_display_name
    author.avatar_url = p.author_avatar
    author.bio = p.author_bio
    author.location = p.author_location
    author.verified = p.author_verified
    author.followers = p.author_followers
    author.following = p.author_following
    author.tweets_count = p.author_tweets
    if p.author_created_at:
        author.created_at = p.author_created_at
    author.fetched_at = datetime.utcnow()
    author.bot_score = bot_detector.score(p)
    await db.flush()
    return author


async def _persist_post(
    db: AsyncSession,
    raw: RawPost,
    *,
    task_id: Optional[int],
    enrich_ai: bool,
) -> Optional[Post]:
    # Skip duplicates
    result = await db.execute(select(Post).where(Post.x_post_id == raw.x_post_id))
    if result.scalar_one_or_none():
        return None

    author = await _upsert_author(db, raw)

    sentiment_label: Optional[str] = None
    sentiment_score: Optional[float] = None
    topic: Optional[str] = None
    embedding_bytes: Optional[bytes] = None

    if enrich_ai:
        sentiment_label, sentiment_score = await sentiment_ai.predict(raw.text)
        topic = await classifier_ai.classify_topic(raw.text)
        embedding_bytes = await embeddings_ai.embed_to_bytes(raw.text)

    post = Post(
        x_post_id=raw.x_post_id,
        author_id=author.id if author else None,
        text=raw.text,
        lang=raw.lang,
        url=raw.url,
        likes=raw.likes,
        retweets=raw.retweets,
        replies=raw.replies,
        quotes=raw.quotes,
        views=raw.views,
        bookmarks=raw.bookmarks,
        hashtags=raw.hashtags,
        mentions=raw.mentions,
        links=raw.links,
        media=raw.media,
        is_retweet=raw.is_retweet,
        is_reply=raw.is_reply,
        has_media=raw.has_media,
        sentiment=sentiment_label,
        sentiment_score=sentiment_score,
        topic=topic,
        relevance_score=None,
        virality_score=_virality_score(raw),
        embedding=embedding_bytes,
        source=raw.source,
        task_id=task_id,
        created_at=raw.created_at.replace(tzinfo=None),
    )
    db.add(post)
    await db.flush()
    return post


async def run_search(task_id: int, filters: SearchFilters, *, enrich_ai: bool = True) -> None:
    """Long-running task: pull posts, enrich, store, broadcast."""
    logger.info(f"[task {task_id}] starting search: {filters.to_x_query()}")
    saved = 0
    seen = 0

    async with db_context() as db:
        task = await db.get(Task, task_id)
        if not task:
            return
        task.status = TaskStatus.RUNNING
        task.started_at = datetime.utcnow()
        await db.commit()

    try:
        async for raw in x_source.search(filters):
            seen += 1
            if not _matches_post_filters(raw, filters):
                continue

            async with db_context() as db:
                post = await _persist_post(db, raw, task_id=task_id, enrich_ai=enrich_ai)

            if post:
                saved += 1
                await ws_manager.broadcast({
                    "type": "post",
                    "data": {
                        "id": post.id,
                        "x_post_id": post.x_post_id,
                        "text": post.text[:280],
                        "author": post.author.username if post.author else None,
                        "likes": post.likes,
                        "retweets": post.retweets,
                        "sentiment": post.sentiment,
                        "created_at": post.created_at.isoformat(),
                    },
                })
                if saved % 10 == 0:
                    async with db_context() as db:
                        task = await db.get(Task, task_id)
                        if task:
                            task.posts_found = saved
                            task.progress = min(0.95, saved / max(filters.max_results, 1))
                            await db.commit()
                    await ws_manager.broadcast({
                        "type": "task",
                        "data": {"id": task_id, "progress": min(0.95, saved / max(filters.max_results, 1)),
                                 "posts_found": saved, "status": "running"},
                    })

        # finished normally
        async with db_context() as db:
            task = await db.get(Task, task_id)
            if task:
                task.status = TaskStatus.COMPLETED
                task.progress = 1.0
                task.posts_found = saved
                task.finished_at = datetime.utcnow()
                await db.commit()
        await ws_manager.broadcast({
            "type": "task",
            "data": {"id": task_id, "status": "completed", "progress": 1.0, "posts_found": saved},
        })
        logger.info(f"[task {task_id}] done — scanned={seen} saved={saved}")

    except Exception as e:
        logger.exception(f"[task {task_id}] failed: {e}")
        async with db_context() as db:
            task = await db.get(Task, task_id)
            if task:
                task.status = TaskStatus.FAILED
                task.error = str(e)
                task.finished_at = datetime.utcnow()
                await db.commit()
        await ws_manager.broadcast({
            "type": "task",
            "data": {"id": task_id, "status": "failed", "error": str(e)},
        })
