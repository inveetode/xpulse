"""TwitterAuth ORM model — stores per-user Twitter OAuth 2.0 credentials."""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class TwitterAuth(Base):
    __tablename__ = "twitter_auth"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True
    )

    twitter_user_id: Mapped[str] = mapped_column(String(64), nullable=False)
    twitter_username: Mapped[str] = mapped_column(String(128), nullable=False)
    twitter_name: Mapped[str] = mapped_column(String(256), nullable=False)
    twitter_avatar: Mapped[str | None] = mapped_column(String(512), nullable=True)

    access_token: Mapped[str] = mapped_column(String(2048), nullable=False)
    refresh_token: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    token_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    scope: Mapped[str | None] = mapped_column(String(256), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), onupdate=func.now(), nullable=True
    )
