"""Sentiment analysis: HuggingFace transformer with lexicon fallback."""
from __future__ import annotations

import asyncio
from typing import Optional, Tuple

from loguru import logger

from app.config import settings

_POS_WORDS = {
    "good", "great", "love", "awesome", "amazing", "wonderful", "excellent", "best",
    "хорошо", "отлично", "люблю", "класс", "круто", "супер", "прекрасно",
}
_NEG_WORDS = {
    "bad", "hate", "terrible", "awful", "worst", "horrible", "disgusting", "stupid",
    "плохо", "ужас", "ненавижу", "отвратительно", "дрянь", "кошмар",
}

_pipeline = None
_pipeline_lock = asyncio.Lock()


async def _get_pipeline():
    global _pipeline
    if settings.AI_LITE_MODE or not settings.AI_ENABLED:
        return None
    async with _pipeline_lock:
        if _pipeline is None:
            try:
                from transformers import pipeline
                _pipeline = await asyncio.to_thread(
                    pipeline,
                    "sentiment-analysis",
                    model=settings.SENTIMENT_MODEL,
                    top_k=None,
                )
                logger.info(f"Sentiment model loaded: {settings.SENTIMENT_MODEL}")
            except Exception as e:
                logger.warning(f"Falling back to lexicon sentiment: {e}")
                _pipeline = False
    return _pipeline or None


def _lexicon_score(text: str) -> Tuple[str, float]:
    t = (text or "").lower()
    pos = sum(1 for w in _POS_WORDS if w in t)
    neg = sum(1 for w in _NEG_WORDS if w in t)
    if pos == neg == 0:
        return "neutral", 0.0
    score = (pos - neg) / max(1, pos + neg)
    label = "positive" if score > 0.15 else "negative" if score < -0.15 else "neutral"
    return label, round(score, 3)


async def predict(text: str) -> Tuple[Optional[str], Optional[float]]:
    if not text:
        return None, None

    pipe = await _get_pipeline()
    if pipe is None:
        return _lexicon_score(text)

    try:
        outputs = await asyncio.to_thread(pipe, text[:512])
        scores = outputs[0] if isinstance(outputs[0], list) else outputs
        best = max(scores, key=lambda s: s["score"])
        label = best["label"].lower()
        # Normalise labels: positive/negative/neutral
        if "pos" in label:
            label = "positive"
        elif "neg" in label:
            label = "negative"
        else:
            label = "neutral"
        return label, round(float(best["score"]), 4)
    except Exception as e:
        logger.warning(f"Sentiment inference failed, using lexicon: {e}")
        return _lexicon_score(text)
