"""Async token-bucket rate limiter."""
from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass


@dataclass
class _Bucket:
    capacity: float
    tokens: float
    refill_per_sec: float
    last: float


class RateLimiter:
    """Multi-key token bucket. Safe for asyncio.gather()."""

    def __init__(self) -> None:
        self._buckets: dict[str, _Bucket] = {}
        self._lock = asyncio.Lock()

    def register(self, key: str, *, per_minute: int) -> None:
        capacity = float(per_minute)
        self._buckets[key] = _Bucket(
            capacity=capacity,
            tokens=capacity,
            refill_per_sec=capacity / 60.0,
            last=time.monotonic(),
        )

    async def acquire(self, key: str, *, cost: float = 1.0) -> None:
        if key not in self._buckets:
            self.register(key, per_minute=60)
        while True:
            async with self._lock:
                b = self._buckets[key]
                now = time.monotonic()
                elapsed = now - b.last
                b.tokens = min(b.capacity, b.tokens + elapsed * b.refill_per_sec)
                b.last = now
                if b.tokens >= cost:
                    b.tokens -= cost
                    return
                wait = (cost - b.tokens) / b.refill_per_sec
            await asyncio.sleep(max(0.05, wait))
