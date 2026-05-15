"""Async job queue with worker pool (asyncio.Queue)."""
from __future__ import annotations

import asyncio
import uuid
from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable, Dict, Optional

from loguru import logger

from app.config import settings


@dataclass
class Job:
    id: str
    fn: Callable[..., Awaitable[Any]]
    args: tuple = ()
    kwargs: dict = field(default_factory=dict)
    name: str = ""


class JobQueue:
    """Multi-worker asyncio queue. Drop-in for Celery in a single-process context."""

    def __init__(self, workers: int = 4) -> None:
        self.workers = workers
        self._queue: asyncio.Queue[Optional[Job]] = asyncio.Queue()
        self._tasks: list[asyncio.Task] = []
        self._jobs: Dict[str, asyncio.Task] = {}
        self._running = False

    async def start(self) -> None:
        if self._running:
            return
        self._running = True
        for i in range(self.workers):
            t = asyncio.create_task(self._worker(i), name=f"jobq-worker-{i}")
            self._tasks.append(t)
        logger.info(f"JobQueue started with {self.workers} workers.")

    async def stop(self) -> None:
        if not self._running:
            return
        for _ in self._tasks:
            await self._queue.put(None)
        await asyncio.gather(*self._tasks, return_exceptions=True)
        self._tasks.clear()
        self._running = False
        logger.info("JobQueue stopped.")

    async def enqueue(
        self,
        fn: Callable[..., Awaitable[Any]],
        *args,
        name: str = "",
        **kwargs,
    ) -> str:
        job = Job(id=str(uuid.uuid4()), fn=fn, args=args, kwargs=kwargs, name=name or fn.__name__)
        await self._queue.put(job)
        return job.id

    async def _worker(self, idx: int) -> None:
        logger.debug(f"worker-{idx} ready")
        while True:
            job = await self._queue.get()
            if job is None:
                return
            try:
                logger.debug(f"worker-{idx} running job {job.name}#{job.id[:8]}")
                await job.fn(*job.args, **job.kwargs)
            except Exception as e:
                logger.exception(f"job {job.name} failed: {e}")


job_queue = JobQueue(workers=max(2, settings.X_MAX_WORKERS // 2))
