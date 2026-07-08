"""Twitter OAuth 1.0a PIN-based routes."""
from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from loguru import logger
from pydantic import BaseModel
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import CurrentUser
from app.database import get_db
from app.models.post import Post
from app.models.twitter_auth import TwitterAuth
from app.services.xquik_import import normalize_xquik_tweet_rows
from app.services import twitter_oauth

router = APIRouter()


# ---------- GET /auth/start ----------

@router.get("/auth/start")
async def auth_start(user: CurrentUser) -> dict:
    """Begin OAuth 1.0a PIN flow. Returns {url, request_token}."""
    if not (twitter_oauth.settings.X_API_KEY and twitter_oauth.settings.X_API_SECRET):
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "Twitter API keys not configured (X_API_KEY / X_API_SECRET in .env)",
        )
    try:
        auth_url, request_token = await twitter_oauth.start_pin_flow(user.id)
    except Exception as exc:
        logger.error(f"Failed to start Twitter PIN flow: {exc}")
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, f"Twitter error: {exc}")
    return {"url": auth_url, "request_token": request_token}


# ---------- POST /auth/pin ----------

class PinVerifyRequest(BaseModel):
    request_token: str
    pin: str


@router.post("/auth/pin")
async def auth_pin(
    body: PinVerifyRequest,
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict:
    """Verify PIN and store access tokens."""
    try:
        access_token, access_token_secret, user_id = await twitter_oauth.verify_pin(
            body.request_token, body.pin
        )
    except KeyError:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Request token expired or unknown")
    except Exception as exc:
        logger.error(f"PIN verification failed: {exc}")
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Invalid PIN: {exc}")

    try:
        me = await twitter_oauth.get_twitter_me(access_token, access_token_secret)
    except Exception as exc:
        logger.error(f"get_twitter_me failed: {exc}")
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, f"Could not fetch Twitter profile: {exc}")

    result = await db.execute(select(TwitterAuth).where(TwitterAuth.user_id == user.id))
    record: TwitterAuth | None = result.scalar_one_or_none()
    if record is None:
        record = TwitterAuth(user_id=user.id)
        db.add(record)

    record.twitter_user_id = str(me.get("id_str", me.get("id", "")))
    record.twitter_username = me.get("screen_name", "")
    record.twitter_name = me.get("name", "")
    record.twitter_avatar = me.get("profile_image_url_https") or me.get("profile_image_url")
    record.access_token = access_token
    record.refresh_token = access_token_secret  # reuse column for OAuth1 secret
    record.token_expires_at = None
    record.scope = "oauth1"

    await db.commit()
    logger.info(f"Twitter connected via PIN for user_id={user.id}, @{record.twitter_username}")
    return {"ok": True, "username": record.twitter_username, "name": record.twitter_name}


# ---------- GET /status ----------

@router.get("/status")
async def twitter_status(
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict:
    result = await db.execute(select(TwitterAuth).where(TwitterAuth.user_id == user.id))
    record: TwitterAuth | None = result.scalar_one_or_none()
    if record is None:
        return {"connected": False, "username": None, "name": None, "avatar": None}
    return {
        "connected": True,
        "username": record.twitter_username,
        "name": record.twitter_name,
        "avatar": record.twitter_avatar,
    }


# ---------- DELETE /disconnect ----------

@router.delete("/disconnect")
async def disconnect_twitter(
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict:
    result = await db.execute(select(TwitterAuth).where(TwitterAuth.user_id == user.id))
    record: TwitterAuth | None = result.scalar_one_or_none()
    if record:
        await db.delete(record)
        await db.commit()
    return {"ok": True}


# ---------- GET /feed ----------

@router.get("/feed")
async def twitter_feed(
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
    count: int = Query(default=20, ge=1, le=100),
) -> dict:
    result = await db.execute(select(TwitterAuth).where(TwitterAuth.user_id == user.id))
    record: TwitterAuth | None = result.scalar_one_or_none()
    if record is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Twitter not connected")

    tweets, source = await twitter_oauth.fetch_home_timeline(
        record.access_token,
        record.refresh_token,  # OAuth1 secret stored here
        count=count,
    )
    return {
        "tweets": tweets,
        "source": source,
        "twitter_username": record.twitter_username,
    }


# ---------- GET /keyword-feed ----------

@router.get("/keyword-feed")
async def keyword_feed(
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
    q: str = Query(..., min_length=1, max_length=512),
    count: int = Query(default=30, ge=1, le=100),
) -> dict:
    """Return posts from local DB matching any of the given keywords (OR-joined query)."""
    # Parse "Bitcoin OR Ethereum OR \"Joe Biden\"" → ["Bitcoin", "Ethereum", "Joe Biden"]
    raw_terms = [t.strip().strip('"') for t in q.split(" OR ") if t.strip()]
    if not raw_terms:
        return {"tweets": [], "query": q, "count": 0, "total_in_db": 0}

    conditions = [Post.text.ilike(f"%{kw}%") for kw in raw_terms]
    stmt = (
        select(Post)
        .where(or_(*conditions))
        .order_by(Post.created_at.desc())
        .limit(count)
    )
    result = await db.execute(stmt)
    posts = result.scalars().all()

    tweets = []
    for p in posts:
        author = p.author
        tweets.append({
            "id": p.x_post_id,
            "text": p.text,
            "created_at": p.created_at.isoformat() if p.created_at else None,
            "lang": p.lang,
            "likes": p.likes,
            "retweets": p.retweets,
            "replies": p.replies,
            "author": {
                "id": author.x_user_id if author else None,
                "name": author.display_name if author else None,
                "username": author.username if author else None,
                "avatar": author.avatar_url if author else None,
                "verified": author.verified if author else False,
            },
        })

    # Total matching count for UI info
    from sqlalchemy import func as sqlfunc
    cnt_result = await db.execute(select(sqlfunc.count()).select_from(Post).where(or_(*conditions)))
    total = cnt_result.scalar_one()

    return {"tweets": tweets, "query": q, "count": len(tweets), "total_in_db": total}


# ---------- GET /my-timeline ----------

@router.get("/my-timeline")
async def my_timeline(
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
    count: int = Query(default=50, ge=1, le=200),
) -> dict:
    """Return all posts in local DB authored by the connected Twitter account."""
    result = await db.execute(select(TwitterAuth).where(TwitterAuth.user_id == user.id))
    record: TwitterAuth | None = result.scalar_one_or_none()
    if record is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Twitter not connected")

    from app.models.author import Author
    stmt = (
        select(Post)
        .join(Author, Post.author_id == Author.id)
        .where(Author.x_user_id == record.twitter_user_id)
        .order_by(Post.created_at.desc())
        .limit(count)
    )
    res = await db.execute(stmt)
    posts = res.scalars().all()

    from sqlalchemy import func as sqlfunc
    cnt = await db.execute(
        select(sqlfunc.count())
        .select_from(Post)
        .join(Author, Post.author_id == Author.id)
        .where(Author.x_user_id == record.twitter_user_id)
    )
    total = cnt.scalar_one()

    tweets = [
        {
            "id": p.x_post_id,
            "text": p.text,
            "created_at": p.created_at.isoformat() if p.created_at else None,
            "lang": p.lang,
            "likes": p.likes,
            "retweets": p.retweets,
            "replies": p.replies,
            "author": {
                "id": p.author.x_user_id if p.author else None,
                "name": p.author.display_name if p.author else None,
                "username": p.author.username if p.author else None,
                "avatar": p.author.avatar_url if p.author else None,
                "verified": p.author.verified if p.author else False,
            },
        }
        for p in posts
    ]
    return {"tweets": tweets, "count": len(tweets), "total_in_db": total,
            "twitter_username": record.twitter_username}


# ---------- POST /sync-tweets ----------

class SyncTweet(BaseModel):
    id: str
    text: str
    created_at: str | None = None
    likes: int = 0
    retweets: int = 0
    replies: int = 0


class SyncTweetsRequest(BaseModel):
    tweets: list[SyncTweet]


class XquikExportRequest(BaseModel):
    rows: list[dict[str, Any]]


@router.post("/sync-xquik-export")
async def sync_xquik_export(
    body: XquikExportRequest,
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict:
    """Normalize Xquik export rows and upsert them into the local post store."""
    tweets = [SyncTweet(**row) for row in normalize_xquik_tweet_rows(body.rows)]
    return await sync_tweets(SyncTweetsRequest(tweets=tweets), user, db)


@router.post("/sync-tweets")
async def sync_tweets(
    body: SyncTweetsRequest,
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict:
    """Upsert scraped tweets (from the user's own Twitter profile) into local DB."""
    result = await db.execute(select(TwitterAuth).where(TwitterAuth.user_id == user.id))
    record: TwitterAuth | None = result.scalar_one_or_none()
    if record is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Twitter not connected")

    from app.models.author import Author
    from datetime import datetime, timezone

    # Get or create author record
    res = await db.execute(select(Author).where(Author.x_user_id == record.twitter_user_id))
    author: Author | None = res.scalar_one_or_none()
    if author is None:
        author = Author(
            x_user_id=record.twitter_user_id,
            username=record.twitter_username or "",
            display_name=record.twitter_name,
            avatar_url=record.twitter_avatar,
        )
        db.add(author)
        await db.flush()
    else:
        author.username = record.twitter_username or author.username
        author.display_name = record.twitter_name or author.display_name
        author.avatar_url = record.twitter_avatar or author.avatar_url

    inserted = updated = 0
    for t in body.tweets:
        if not t.id or not t.text:
            continue
        existing = await db.execute(select(Post).where(Post.x_post_id == t.id))
        post: Post | None = existing.scalar_one_or_none()

        dt: datetime | None = None
        if t.created_at:
            try:
                dt = datetime.fromisoformat(t.created_at.replace("Z", "+00:00"))
            except ValueError:
                pass

        if post is None:
            post = Post(
                x_post_id=t.id,
                text=t.text,
                lang="en",
                likes=t.likes,
                retweets=t.retweets,
                replies=t.replies,
                created_at=dt,
                author_id=author.id,
                source="sync",
            )
            db.add(post)
            inserted += 1
        else:
            post.likes = t.likes
            post.retweets = t.retweets
            post.replies = t.replies
            updated += 1

    await db.commit()
    logger.info(f"sync-tweets user={user.id}: inserted={inserted} updated={updated}")
    return {"ok": True, "inserted": inserted, "updated": updated}
