"""WebSocket connection manager — broadcast events to all subscribers."""
from __future__ import annotations

import asyncio
import json
from typing import Any, Set

from fastapi import WebSocket
from loguru import logger


class ConnectionManager:
    def __init__(self) -> None:
        self._active: Set[WebSocket] = set()
        self._lock = asyncio.Lock()

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        async with self._lock:
            self._active.add(ws)
        logger.debug(f"WS connect — total={len(self._active)}")

    async def register(self, ws: WebSocket) -> None:
        """Register an already-accepted WebSocket (no second accept() call)."""
        async with self._lock:
            self._active.add(ws)
        logger.debug(f"WS register — total={len(self._active)}")

    async def disconnect(self, ws: WebSocket) -> None:
        async with self._lock:
            self._active.discard(ws)
        logger.debug(f"WS disconnect — total={len(self._active)}")

    @property
    def count(self) -> int:
        return len(self._active)

    async def broadcast(self, payload: dict[str, Any]) -> None:
        """Push JSON payload to every connected client."""
        if not self._active:
            return
        msg = json.dumps(payload, default=str, ensure_ascii=False)
        dead: list[WebSocket] = []
        for ws in list(self._active):
            try:
                await ws.send_text(msg)
            except Exception as e:
                logger.debug(f"WS send failed, removing client: {e}")
                dead.append(ws)
        if dead:
            async with self._lock:
                for ws in dead:
                    self._active.discard(ws)


ws_manager = ConnectionManager()
