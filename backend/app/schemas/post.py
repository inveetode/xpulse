from __future__ import annotations

from datetime import datetime
from typing import Any, List, Optional

from pydantic import BaseModel, ConfigDict


class AuthorOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    x_user_id: str
    username: str
    display_name: Optional[str] = None
    avatar_url: Optional[str] = None
    verified: bool = False
    followers: int = 0
    bot_score: Optional[float] = None


class PostOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    x_post_id: str
    author: Optional[AuthorOut] = None

    text: str
    lang: Optional[str] = None
    url: Optional[str] = None

    likes: int = 0
    retweets: int = 0
    replies: int = 0
    quotes: int = 0
    views: int = 0
    bookmarks: int = 0

    hashtags: List[str] = []
    mentions: List[str] = []
    links: List[str] = []
    media: List[dict[str, Any]] = []

    is_retweet: bool = False
    is_reply: bool = False
    has_media: bool = False

    sentiment: Optional[str] = None
    sentiment_score: Optional[float] = None
    topic: Optional[str] = None
    relevance_score: Optional[float] = None
    virality_score: Optional[float] = None

    saved: bool = False
    source: str = "api"

    created_at: datetime
    fetched_at: datetime
