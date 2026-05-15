"""Lightweight heuristic bot-detector for X authors.

Outputs a 0..1 score where 1.0 = very likely automated.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from app.services.x_client import RawPost


def _account_age_days(created_at: datetime | None) -> int:
    if not created_at:
        return 9999
    if created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=timezone.utc)
    return max(0, (datetime.now(timezone.utc) - created_at).days)


def score(p: RawPost) -> float:
    """Combine simple signals into a heuristic bot probability."""
    s = 0.0
    age = _account_age_days(p.author_created_at)
    if age < 30:
        s += 0.25
    elif age < 180:
        s += 0.1

    if p.author_followers and p.author_following:
        ratio = p.author_following / max(1, p.author_followers)
        if ratio > 10:
            s += 0.2
        elif ratio > 3:
            s += 0.1

    if p.author_tweets > 50_000:
        s += 0.15
    if not p.author_bio:
        s += 0.1
    if (p.author_display_name or "").lower() == (p.author_username or "").lower():
        s += 0.05

    text = (p.text or "").lower()
    if any(w in text for w in ["join now", "free crypto", "dm me", "click link", "airdrop", "free nft"]):
        s += 0.25

    return min(1.0, round(s, 3))
