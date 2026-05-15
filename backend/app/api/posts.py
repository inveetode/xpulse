"""Posts router — list, get, save, semantic search."""
from __future__ import annotations

import re
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai import embeddings as embeddings_ai
from app.core.security import CurrentUser
from app.database import get_db
from app.models.post import Post
from app.schemas.common import PageMeta, Paginated
from app.schemas.post import PostOut

router = APIRouter()


@router.get("", response_model=Paginated[PostOut])
async def list_posts(
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
    q: Optional[str] = Query(None, description="Full-text contains"),
    hashtag: Optional[str] = None,
    lang: Optional[str] = None,
    sentiment: Optional[str] = None,
    saved: Optional[bool] = None,
    sort: str = Query("created_at", regex="^(created_at|fetched_at|likes|retweets|views|virality_score)$"),
    order: str = Query("desc", regex="^(asc|desc)$"),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=500),
) -> Paginated[PostOut]:
    stmt = select(Post)
    if q:
        stmt = stmt.where(Post.text.ilike(f"%{q}%"))
    if hashtag:
        # JSON contains — works across SQLite & PG via cast(... AS TEXT)
        like = f'%"{hashtag.lstrip("#")}"%'
        stmt = stmt.where(func.cast(Post.hashtags, type_=type(Post.hashtags.type)).cast(__import__("sqlalchemy").String).ilike(like))
    if lang:
        stmt = stmt.where(Post.lang == lang)
    if sentiment:
        stmt = stmt.where(Post.sentiment == sentiment)
    if saved is not None:
        stmt = stmt.where(Post.saved == saved)

    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = (await db.execute(count_stmt)).scalar_one()

    sort_col = getattr(Post, sort)
    stmt = stmt.order_by(desc(sort_col) if order == "desc" else sort_col)
    stmt = stmt.limit(page_size).offset((page - 1) * page_size)

    rows = (await db.execute(stmt)).scalars().all()
    return Paginated(
        items=[PostOut.model_validate(r) for r in rows],
        meta=PageMeta(total=total, page=page, page_size=page_size,
                      pages=max(1, (total + page_size - 1) // page_size)),
    )


@router.get("/{post_id}", response_model=PostOut)
async def get_post(
    post_id: int,
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> PostOut:
    p = await db.get(Post, post_id)
    if not p:
        raise HTTPException(404, "Post not found")
    return PostOut.model_validate(p)


@router.post("/{post_id}/save", response_model=PostOut)
async def save_post(
    post_id: int,
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> PostOut:
    p = await db.get(Post, post_id)
    if not p:
        raise HTTPException(404, "Post not found")
    p.saved = not p.saved
    await db.commit()
    await db.refresh(p)
    return PostOut.model_validate(p)


@router.post("/semantic", response_model=list[PostOut])
async def semantic_search(
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
    query: str = Query(..., min_length=2),
    limit: int = Query(20, ge=1, le=200),
) -> list[PostOut]:
    """Return posts most similar to `query` using stored embeddings."""
    target = await embeddings_ai.embed(query)
    rows = (await db.execute(select(Post).where(Post.embedding.is_not(None)).limit(5000))).scalars().all()

    scored: list[tuple[float, Post]] = []
    for p in rows:
        try:
            vec = embeddings_ai.bytes_to_vec(p.embedding)
            if vec.shape == target.shape:
                sim = embeddings_ai.cosine(target, vec)
                scored.append((sim, p))
        except Exception:
            continue
    scored.sort(key=lambda x: x[0], reverse=True)
    return [PostOut.model_validate(p) for _, p in scored[:limit]]
