"""Summarise a batch of posts into a brief digest."""
from __future__ import annotations

import asyncio
from typing import List

from loguru import logger

from app.config import settings

_pipe = None
_pipe_lock = asyncio.Lock()


async def _get_pipe():
    global _pipe
    if settings.AI_LITE_MODE or not settings.AI_ENABLED:
        return None
    async with _pipe_lock:
        if _pipe is None:
            try:
                from transformers import pipeline
                _pipe = await asyncio.to_thread(
                    pipeline, "summarization", model="csebuetnlp/mT5_multilingual_XLSum"
                )
                logger.info("Summariser loaded.")
            except Exception as e:
                logger.warning(f"Summariser unavailable: {e}")
                _pipe = False
    return _pipe or None


def _extractive_summary(texts: List[str], max_chars: int = 600) -> str:
    """Trivial fallback: top-engagement sample joined."""
    joined = " ".join(t.strip() for t in texts if t)
    return joined[:max_chars] + ("…" if len(joined) > max_chars else "")


async def summarize(texts: List[str], *, max_chars: int = 600) -> str:
    if not texts:
        return ""
    pipe = await _get_pipe()
    if pipe is None:
        return _extractive_summary(texts, max_chars)
    try:
        combined = " ".join(texts)[: 3000]
        out = await asyncio.to_thread(pipe, combined, max_length=180, min_length=40, truncation=True)
        return out[0]["summary_text"]
    except Exception as e:
        logger.warning(f"Summariser failed: {e}")
        return _extractive_summary(texts, max_chars)
