"""Sentence embeddings — local SBERT or OpenAI."""
from __future__ import annotations

import asyncio
import hashlib
from typing import List, Optional

import numpy as np
from loguru import logger

from app.config import settings

_model = None
_model_lock = asyncio.Lock()
DIM_FALLBACK = 64


async def _get_model():
    global _model
    if settings.AI_LITE_MODE or settings.EMBEDDINGS_BACKEND != "local":
        return None
    async with _model_lock:
        if _model is None:
            try:
                from sentence_transformers import SentenceTransformer
                _model = await asyncio.to_thread(SentenceTransformer, settings.EMBEDDINGS_MODEL)
                logger.info(f"Embeddings model loaded: {settings.EMBEDDINGS_MODEL}")
            except Exception as e:
                logger.warning(f"Embeddings model unavailable: {e}")
                _model = False
    return _model or None


def _hash_embedding(text: str, dim: int = DIM_FALLBACK) -> np.ndarray:
    """Deterministic fallback: hash-based pseudo-embedding."""
    digest = hashlib.sha256(text.encode("utf-8")).digest()
    rep = (digest * ((dim * 4 // len(digest)) + 1))[: dim * 4]
    arr = np.frombuffer(rep, dtype=np.uint32).astype(np.float32)
    norm = np.linalg.norm(arr) or 1.0
    return arr / norm


async def embed(text: str) -> np.ndarray:
    if not text:
        return np.zeros(DIM_FALLBACK, dtype=np.float32)

    model = await _get_model()
    if model is None:
        return _hash_embedding(text)

    try:
        vec = await asyncio.to_thread(model.encode, text, convert_to_numpy=True, normalize_embeddings=True)
        return vec.astype(np.float32)
    except Exception as e:
        logger.warning(f"Embedding failed, using hash: {e}")
        return _hash_embedding(text)


async def embed_to_bytes(text: str) -> bytes:
    vec = await embed(text)
    return vec.tobytes()


def bytes_to_vec(blob: bytes) -> np.ndarray:
    return np.frombuffer(blob, dtype=np.float32)


def cosine(a: np.ndarray, b: np.ndarray) -> float:
    if a.shape != b.shape:
        return 0.0
    na = np.linalg.norm(a) or 1.0
    nb = np.linalg.norm(b) or 1.0
    return float(np.dot(a, b) / (na * nb))
