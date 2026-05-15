"""Analytics endpoints powering the dashboard widgets."""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai import summarizer
from app.ai import trends as trends_ai
from app.core.security import CurrentUser
from app.database import get_db
from app.models.author import Author
from app.models.post import Post
from app.models.task import Task, TaskStatus
from app.ws.manager import ws_manager

router = APIRouter()


@router.get("/dashboard")
async def dashboard(
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict[str, Any]:
    total_posts = (await db.execute(select(func.count(Post.id)))).scalar_one()
    unique_authors = (await db.execute(select(func.count(Author.id)))).scalar_one()
    active_tasks = (
        await db.execute(
            select(func.count(Task.id)).where(Task.status == TaskStatus.RUNNING)
        )
    ).scalar_one()

    one_min_ago = datetime.utcnow() - timedelta(minutes=1)
    speed = (
        await db.execute(
            select(func.count(Post.id)).where(Post.fetched_at >= one_min_ago)
        )
    ).scalar_one()

    return {
        "posts_total": int(total_posts or 0),
        "authors_total": int(unique_authors or 0),
        "active_tasks": int(active_tasks or 0),
        "ws_clients": ws_manager.count,
        "speed_per_minute": int(speed or 0),
    }


@router.get("/timeseries")
async def timeseries(
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
    hours: int = Query(24, ge=1, le=24 * 30),
    bucket_minutes: int = Query(60, ge=5, le=720),
) -> list[dict]:
    """Aggregated post counts in time buckets."""
    cutoff = datetime.utcnow() - timedelta(hours=hours)
    stmt = (
        select(Post.created_at)
        .where(Post.created_at >= cutoff)
        .order_by(Post.created_at)
    )
    rows = (await db.execute(stmt)).scalars().all()

    buckets: dict[datetime, int] = {}
    for ts in rows:
        if not ts:
            continue
        bucket = ts.replace(
            minute=(ts.minute // bucket_minutes) * bucket_minutes,
            second=0, microsecond=0,
        )
        buckets[bucket] = buckets.get(bucket, 0) + 1

    return [
        {"t": k.isoformat(), "count": v}
        for k, v in sorted(buckets.items())
    ]


@router.get("/top")
async def top_lists(
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
    limit: int = 25,
) -> dict[str, Any]:
    rows = (
        await db.execute(
            select(Post).order_by(desc(Post.fetched_at)).limit(5000)
        )
    ).scalars().all()
    return {
        "hashtags": trends_ai.top_hashtags(rows, top_k=limit),
        "keywords": trends_ai.top_keywords(rows, top_k=limit),
    }


@router.get("/trending")
async def trending(
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
    window_hours: int = 2,
) -> list[tuple[str, float]]:
    rows = (
        await db.execute(
            select(Post)
            .where(Post.created_at >= datetime.utcnow() - timedelta(hours=window_hours * 6))
            .limit(10_000)
        )
    ).scalars().all()
    return trends_ai.trending_hashtags(rows, window_hours=window_hours)


@router.get("/summary")
async def ai_summary(
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
    hashtag: str | None = None,
    limit: int = 30,
) -> dict[str, str]:
    stmt = select(Post).order_by(desc(Post.likes)).limit(limit)
    if hashtag:
        like = f'%"{hashtag.lstrip("#")}"%'
        stmt = stmt.where(
            func.cast(Post.hashtags, __import__("sqlalchemy").String).ilike(like)
        )
    rows = (await db.execute(stmt)).scalars().all()
    digest = await summarizer.summarize([r.text for r in rows])
    return {"summary": digest, "based_on_posts": len(rows)}
