"""Proxy rotation pool with health-tracking."""
from __future__ import annotations

import asyncio
import random
import time
from dataclasses import dataclass, field
from typing import List, Optional

import httpx
from loguru import logger


@dataclass
class _ProxyState:
    url: str
    score: float = 1.0
    failures: int = 0
    latency_ms: Optional[float] = None
    last_checked: float = 0.0
    in_use: int = 0


class ProxyPool:
    """Round-robin pool with score-weighted picking + async health checks."""

    def __init__(self, proxies: List[str] | None = None, *, rotate_every: int = 20) -> None:
        self._proxies: List[_ProxyState] = [_ProxyState(url=u) for u in (proxies or [])]
        self._lock = asyncio.Lock()
        self._counter = 0
        self.rotate_every = rotate_every

    def __bool__(self) -> bool:
        return bool(self._proxies)

    async def add(self, url: str) -> None:
        async with self._lock:
            if not any(p.url == url for p in self._proxies):
                self._proxies.append(_ProxyState(url=url))

    async def remove(self, url: str) -> None:
        async with self._lock:
            self._proxies = [p for p in self._proxies if p.url != url]

    async def pick(self) -> Optional[str]:
        async with self._lock:
            if not self._proxies:
                return None
            alive = [p for p in self._proxies if p.score > 0.0]
            if not alive:
                return None
            self._counter += 1
            # Weighted random by score
            weights = [p.score for p in alive]
            choice = random.choices(alive, weights=weights, k=1)[0]
            choice.in_use += 1
            return choice.url

    async def report(self, url: str, ok: bool, latency_ms: Optional[float] = None) -> None:
        async with self._lock:
            for p in self._proxies:
                if p.url == url:
                    p.in_use = max(0, p.in_use - 1)
                    if ok:
                        p.score = min(1.0, p.score + 0.05)
                        if latency_ms is not None:
                            p.latency_ms = latency_ms
                    else:
                        p.failures += 1
                        p.score = max(0.0, p.score - 0.2)
                    return

    async def health_check(self, *, target: str = "https://httpbin.org/ip") -> None:
        async def _check(p: _ProxyState):
            try:
                start = time.perf_counter()
                async with httpx.AsyncClient(proxy=p.url, timeout=10.0) as cli:
                    r = await cli.get(target)
                latency = (time.perf_counter() - start) * 1000
                ok = r.status_code == 200
                await self.report(p.url, ok, latency_ms=latency if ok else None)
            except Exception as e:
                logger.debug(f"Proxy {p.url} health check failed: {e}")
                await self.report(p.url, ok=False)

        await asyncio.gather(*(_check(p) for p in list(self._proxies)))


proxy_pool = ProxyPool()
