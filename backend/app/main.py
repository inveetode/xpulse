"""FastAPI application entry point."""
from __future__ import annotations

import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, ORJSONResponse
from loguru import logger

from app import __version__
from app.api import (
    accounts,
    analytics,
    auth,
    exports,
    logs as logs_api,
    posts,
    presets,
    proxies,
    search,
    tasks,
    twitter as twitter_api,
    websocket,
)
from app.config import settings
from app.core.logging import setup_logging
from app.core.security import bootstrap_default_user
from app.database import init_db
from app.services.queue import job_queue
from app.services.scheduler import scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan — startup & shutdown hooks."""
    setup_logging()
    settings.assert_production_safety()
    logger.info(f"🚀  Starting {settings.APP_NAME} v{__version__}  env={settings.APP_ENV}")

    await init_db()
    await bootstrap_default_user()
    await job_queue.start()

    if settings.SCHEDULER_ENABLED:
        scheduler.start()
        logger.info("Scheduler started.")

    yield

    logger.info("👋  Shutting down …")
    await job_queue.stop()
    if settings.SCHEDULER_ENABLED:
        scheduler.shutdown(wait=False)


_is_dev = settings.APP_ENV != "production"

app = FastAPI(
    title=settings.APP_NAME,
    version=__version__,
    description="X (Twitter) OSINT & Analytics Terminal",
    default_response_class=ORJSONResponse,
    lifespan=lifespan,
    docs_url="/docs" if _is_dev else None,
    redoc_url="/redoc" if _is_dev else None,
    openapi_url="/openapi.json" if _is_dev else None,
)

# ---------- Middleware ----------

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Accept"],
)


@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    elapsed_ms = (time.perf_counter() - start) * 1000
    response.headers["X-Process-Time-ms"] = f"{elapsed_ms:.2f}"
    return response


# ---------- Routers ----------

API_PREFIX = "/api"

app.include_router(auth.router, prefix=f"{API_PREFIX}/auth", tags=["auth"])
app.include_router(search.router, prefix=f"{API_PREFIX}/search", tags=["search"])
app.include_router(posts.router, prefix=f"{API_PREFIX}/posts", tags=["posts"])
app.include_router(tasks.router, prefix=f"{API_PREFIX}/tasks", tags=["tasks"])
app.include_router(presets.router, prefix=f"{API_PREFIX}/presets", tags=["presets"])
app.include_router(analytics.router, prefix=f"{API_PREFIX}/analytics", tags=["analytics"])
app.include_router(accounts.router, prefix=f"{API_PREFIX}/accounts", tags=["accounts"])
app.include_router(proxies.router, prefix=f"{API_PREFIX}/proxies", tags=["proxies"])
app.include_router(exports.router, prefix=f"{API_PREFIX}/export", tags=["export"])
app.include_router(logs_api.router, prefix=f"{API_PREFIX}/logs", tags=["logs"])
app.include_router(twitter_api.router, prefix=f"{API_PREFIX}/twitter", tags=["twitter"])
app.include_router(websocket.router, tags=["websocket"])


# ---------- Health / root ----------

@app.get("/health", include_in_schema=False)
async def health() -> dict:
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "version": __version__,
        "env": settings.APP_ENV,
    }


@app.get("/", include_in_schema=False)
async def root() -> dict:
    return {
        "message": "XPulse backend is alive.",
        "docs": "/docs",
        "health": "/health",
    }


# ---------- Global exception handler ----------

@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception(f"Unhandled error on {request.url.path}: {exc}")
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"},
    )
