"""Trend detection — hashtag / phrase resurgence via temporal Z-score."""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime, timedelta
from typing import Iterable, List, Tuple

from app.models.post import Post


def top_hashtags(posts: Iterable[Post], top_k: int = 25) -> List[Tuple[str, int]]:
    c: Counter[str] = Counter()
    for p in posts:
        for tag in (p.hashtags or []):
            c[tag.lower()] += 1
    return c.most_common(top_k)


def top_keywords(posts: Iterable[Post], top_k: int = 25) -> List[Tuple[str, int]]:
    """Naive word counter (stripped of stopwords)."""
    import re

    STOP = {"the", "a", "an", "and", "or", "is", "in", "of", "to", "i", "you", "we",
            "this", "that", "it", "for", "on", "with", "rt", "и", "в", "не", "на",
            "что", "как", "это", "по", "из", "за"}
    c: Counter[str] = Counter()
    for p in posts:
        for w in re.findall(r"[A-Za-zА-Яа-яЁё0-9_#]+", (p.text or "").lower()):
            if len(w) > 2 and w not in STOP and not w.startswith("@") and not w.startswith("http"):
                c[w] += 1
    return c.most_common(top_k)


def trending_hashtags(
    posts: List[Post], *, window_hours: int = 2, top_k: int = 15
) -> List[Tuple[str, float]]:
    """Detect hashtags whose recent window count is anomalous vs baseline."""
    now = datetime.utcnow()
    cutoff = now - timedelta(hours=window_hours)
    recent_counts: Counter[str] = Counter()
    base_counts: defaultdict[str, list[int]] = defaultdict(list)

    for p in posts:
        for tag in (p.hashtags or []):
            tag = tag.lower()
            if p.created_at >= cutoff:
                recent_counts[tag] += 1
            else:
                base_counts[tag].append(1)

    scores: List[Tuple[str, float]] = []
    for tag, recent in recent_counts.items():
        baseline = sum(base_counts.get(tag, [])) / max(1, window_hours * 12)
        z = recent / max(1.0, baseline)
        scores.append((tag, round(z, 2)))
    scores.sort(key=lambda x: x[1], reverse=True)
    return scores[:top_k]
