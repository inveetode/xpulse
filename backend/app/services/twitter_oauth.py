"""Twitter OAuth 1.0a PIN-based authentication service."""
from __future__ import annotations

import asyncio
import time
from typing import Any

from loguru import logger
from requests_oauthlib import OAuth1Session

from app.config import settings

# In-memory pending requests: {request_token: {secret, user_id, created_at}}
_pending: dict[str, dict] = {}
_TTL_SECONDS = 600


def _cleanup_pending() -> None:
    now = time.time()
    expired = [k for k, v in _pending.items() if now - v["created_at"] > _TTL_SECONDS]
    for k in expired:
        del _pending[k]


async def start_pin_flow(user_id: int) -> tuple[str, str]:
    """Fetch a request token and return (auth_url, request_token)."""
    _cleanup_pending()

    def _sync() -> tuple[str, str]:
        oauth = OAuth1Session(
            settings.X_API_KEY,
            client_secret=settings.X_API_SECRET,
            callback_uri="oob",
        )
        resp = oauth.fetch_request_token("https://api.twitter.com/oauth/request_token")
        return resp["oauth_token"], resp["oauth_token_secret"]

    token, secret = await asyncio.to_thread(_sync)
    _pending[token] = {"secret": secret, "user_id": user_id, "created_at": time.time()}
    auth_url = f"https://api.twitter.com/oauth/authorize?oauth_token={token}"
    return auth_url, token


async def verify_pin(request_token: str, pin: str) -> tuple[str, str, int]:
    """Exchange PIN for access tokens. Returns (access_token, access_token_secret, user_id)."""
    _cleanup_pending()
    entry = _pending.pop(request_token)
    request_secret: str = entry["secret"]
    user_id: int = entry["user_id"]

    def _sync() -> tuple[str, str]:
        oauth = OAuth1Session(
            settings.X_API_KEY,
            client_secret=settings.X_API_SECRET,
            resource_owner_key=request_token,
            resource_owner_secret=request_secret,
            verifier=pin.strip(),
        )
        tokens = oauth.fetch_access_token("https://api.twitter.com/oauth/access_token")
        return tokens["oauth_token"], tokens["oauth_token_secret"]

    access_token, access_token_secret = await asyncio.to_thread(_sync)
    return access_token, access_token_secret, user_id


async def get_twitter_me(access_token: str, access_token_secret: str) -> dict[str, Any]:
    """Get authenticated user info via Twitter API v1.1."""
    def _sync() -> dict:
        oauth = OAuth1Session(
            settings.X_API_KEY,
            client_secret=settings.X_API_SECRET,
            resource_owner_key=access_token,
            resource_owner_secret=access_token_secret,
        )
        resp = oauth.get(
            "https://api.twitter.com/1.1/account/verify_credentials.json",
            params={"include_entities": "false", "skip_status": "true"},
        )
        resp.raise_for_status()
        return resp.json()

    return await asyncio.to_thread(_sync)


async def fetch_home_timeline(
    access_token: str,
    access_token_secret: str,
    count: int = 20,
) -> tuple[list[dict[str, Any]], str]:
    """Fetch home timeline (or own tweets as fallback) via Twitter API v1.1.

    Returns (tweets_list, source) where source is 'timeline' or 'own'.
    """
    def _sync() -> tuple[list[dict], str]:
        oauth = OAuth1Session(
            settings.X_API_KEY,
            client_secret=settings.X_API_SECRET,
            resource_owner_key=access_token,
            resource_owner_secret=access_token_secret,
        )
        resp = oauth.get(
            "https://api.twitter.com/1.1/statuses/home_timeline.json",
            params={"count": count, "tweet_mode": "extended"},
        )
        if resp.status_code == 200:
            return resp.json(), "timeline"

        logger.warning(f"Home timeline returned {resp.status_code}, falling back to user_timeline")
        resp2 = oauth.get(
            "https://api.twitter.com/1.1/statuses/user_timeline.json",
            params={"count": count, "tweet_mode": "extended"},
        )
        if resp2.status_code == 200:
            return resp2.json(), "own"

        logger.warning(f"user_timeline also failed: {resp2.status_code} {resp2.text[:200]}")
        return [], "own"

    return await asyncio.to_thread(_sync)
