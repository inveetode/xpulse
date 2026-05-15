"""System logs viewer."""
from __future__ import annotations

from pathlib import Path
from typing import Annotated, List

from fastapi import APIRouter, Depends, Query

from app.core.security import CurrentUser

router = APIRouter()
LOG_PATH = Path("logs/xpulse.log")


@router.get("")
async def tail_logs(
    user: CurrentUser,
    lines: int = Query(200, ge=1, le=5000),
) -> dict:
    """Return last N lines of the log file."""
    if not LOG_PATH.exists():
        return {"lines": []}
    # Efficient tail: read last ~chunk and split
    with LOG_PATH.open("rb") as f:
        f.seek(0, 2)
        size = f.tell()
        chunk = min(size, 1024 * 64)
        f.seek(size - chunk)
        data = f.read().decode("utf-8", errors="replace")
    return {"lines": data.splitlines()[-lines:]}
