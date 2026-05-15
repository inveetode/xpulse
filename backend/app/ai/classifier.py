"""Zero-shot topic classifier with TF-IDF fallback."""
from __future__ import annotations

import asyncio
import re
from typing import List, Optional

from loguru import logger

from app.config import settings

DEFAULT_TOPICS = [
    "politics", "tech", "finance", "sports", "entertainment",
    "science", "health", "crypto", "war", "education", "memes",
]

_clf = None
_clf_lock = asyncio.Lock()

_KEYWORDS = {
    "politics": {"election", "vote", "president", "senate", "выборы", "президент"},
    "tech": {"ai", "code", "github", "python", "javascript", "openai", "anthropic"},
    "finance": {"stock", "market", "fed", "inflation", "акции", "рынок"},
    "sports": {"goal", "match", "league", "nba", "fifa", "матч"},
    "entertainment": {"movie", "song", "album", "netflix", "сериал", "фильм"},
    "science": {"research", "study", "paper", "journal", "discovery", "исследование"},
    "health": {"covid", "vaccine", "doctor", "hospital", "врач", "здоровье"},
    "crypto": {"btc", "eth", "bitcoin", "ethereum", "blockchain", "криптовалюта"},
    "war": {"war", "conflict", "soldier", "missile", "война", "конфликт"},
    "education": {"university", "school", "exam", "homework", "университет"},
    "memes": {"meme", "lol", "lmao", "мем"},
}


async def _get_clf():
    global _clf
    if settings.AI_LITE_MODE or not settings.AI_ENABLED:
        return None
    async with _clf_lock:
        if _clf is None:
            try:
                from transformers import pipeline
                _clf = await asyncio.to_thread(
                    pipeline,
                    "zero-shot-classification",
                    model="MoritzLaurer/mDeBERTa-v3-base-mnli-xnli",
                )
                logger.info("Zero-shot classifier loaded.")
            except Exception as e:
                logger.warning(f"Zero-shot classifier unavailable: {e}")
                _clf = False
    return _clf or None


def _keyword_topic(text: str) -> Optional[str]:
    t = (text or "").lower()
    tokens = set(re.findall(r"[a-zа-яё0-9]+", t))
    scores = {topic: len(tokens & kw) for topic, kw in _KEYWORDS.items()}
    best, count = max(scores.items(), key=lambda kv: kv[1])
    return best if count else None


async def classify_topic(text: str, candidates: Optional[List[str]] = None) -> Optional[str]:
    if not text:
        return None
    candidates = candidates or DEFAULT_TOPICS

    clf = await _get_clf()
    if clf is None:
        return _keyword_topic(text)

    try:
        out = await asyncio.to_thread(clf, text[:512], candidates)
        return out["labels"][0]
    except Exception as e:
        logger.warning(f"Classifier failed, using keywords: {e}")
        return _keyword_topic(text)
