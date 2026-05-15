"""Lightweight async cache abstraction (in-memory; redis if configured)."""
from __future__ import annotations

import asyncio
import time
from typing import Any, Optional

from app.config import settings


class _MemoryCache:
    """TTL-based async-friendly in-memory cache."""

    def __init__(self) -> None:
        self._store: dict[str, tuple[float, Any]] = {}
        self._lock = asyncio.Lock()

    async def get(self, key: str) -> Optional[Any]:
        async with self._lock:
            entry = self._store.get(key)
            if not entry:
                return None
            expires_at, value = entry
            if expires_at and expires_at < time.time():
                self._store.pop(key, None)
                return None
            return value

    async def set(self, key: str, value: Any, ttl_sec: int = 60) -> None:
        async with self._lock:
            expires_at = time.time() + ttl_sec if ttl_sec else 0
            self._store[key] = (expires_at, value)

    async def delete(self, key: str) -> None:
        async with self._lock:
            self._store.pop(key, None)

    async def clear(self) -> None:
        async with self._lock:
            self._store.clear()


# Lazily-initialized singleton.
cache: _MemoryCache = _MemoryCache()


def get_cache() -> _MemoryCache:
    """Return the active cache backend. Stubs for Redis can wrap the same interface."""
    if settings.CACHE_BACKEND == "redis":  # pragma: no cover
        # TODO: wire `redis.asyncio.Redis` with the same get/set/delete interface.
        return cache
    return cache
