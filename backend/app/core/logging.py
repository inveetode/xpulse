"""Centralised logging via loguru with structured output."""
from __future__ import annotations

import logging
import sys
from pathlib import Path

from loguru import logger

from app.config import settings

_LOG_PATH = Path("logs")
_LOG_PATH.mkdir(parents=True, exist_ok=True)


class _InterceptHandler(logging.Handler):
    """Forward standard logging records to loguru."""

    def emit(self, record: logging.LogRecord) -> None:  # noqa: D401
        try:
            level = logger.level(record.levelname).name
        except ValueError:
            level = record.levelno
        frame, depth = logging.currentframe(), 2
        while frame and frame.f_code.co_filename == logging.__file__:
            frame = frame.f_back  # type: ignore[assignment]
            depth += 1
        logger.opt(depth=depth, exception=record.exc_info).log(level, record.getMessage())


def setup_logging() -> None:
    """Configure loguru sinks once at startup."""
    logger.remove()

    logger.add(
        sys.stdout,
        level=settings.LOG_LEVEL,
        backtrace=True,
        diagnose=settings.APP_DEBUG,
        format=(
            "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> "
            "| <level>{level: <8}</level> "
            "| <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> "
            "- <level>{message}</level>"
        ),
    )

    logger.add(
        _LOG_PATH / "xpulse.log",
        rotation="20 MB",
        retention="14 days",
        compression="zip",
        level=settings.LOG_LEVEL,
        enqueue=True,
        backtrace=True,
        diagnose=False,
    )

    # Redirect stdlib logging to loguru
    logging.basicConfig(handlers=[_InterceptHandler()], level=0, force=True)
    for noisy in ("uvicorn", "uvicorn.error", "uvicorn.access", "sqlalchemy.engine"):
        logging.getLogger(noisy).handlers = [_InterceptHandler()]
        logging.getLogger(noisy).propagate = False
