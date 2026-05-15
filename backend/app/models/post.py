"""Parsed X posts."""
from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    LargeBinary,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Post(Base):
    __tablename__ = "posts"
    __table_args__ = (
        Index("ix_posts_created_at", "created_at"),
        Index("ix_posts_author_id", "author_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    x_post_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)

    author_id: Mapped[int | None] = mapped_column(
        ForeignKey("authors.id", ondelete="SET NULL"), nullable=True
    )
    author = relationship("Author", back_populates="posts", lazy="selectin")

    text: Mapped[str] = mapped_column(Text, nullable=False)
    lang: Mapped[str | None] = mapped_column(String(8), nullable=True)
    url: Mapped[str | None] = mapped_column(String(512), nullable=True)

    likes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    retweets: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    replies: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    quotes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    views: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    bookmarks: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    hashtags: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    mentions: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    links: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    media: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)

    is_retweet: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_reply: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    has_media: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    sentiment: Mapped[str | None] = mapped_column(String(16), nullable=True)
    sentiment_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    topic: Mapped[str | None] = mapped_column(String(64), nullable=True)
    relevance_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    virality_score: Mapped[float | None] = mapped_column(Float, nullable=True)

    embedding: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)

    saved: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    source: Mapped[str] = mapped_column(String(16), default="api", nullable=False)
    task_id: Mapped[int | None] = mapped_column(
        ForeignKey("tasks.id", ondelete="SET NULL"), nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    fetched_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False
    )
