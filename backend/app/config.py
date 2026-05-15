"""Application configuration loaded from environment variables.

All settings are typed and validated via Pydantic v2.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import List, Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Singleton settings instance."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ----- Core -----
    APP_NAME: str = "XPulse"
    APP_ENV: Literal["development", "production"] = "development"
    APP_DEBUG: bool = True
    APP_HOST: str = "0.0.0.0"
    APP_PORT: int = 8000
    APP_TIMEZONE: str = "UTC"
    LOG_LEVEL: str = "INFO"

    # ----- Security -----
    JWT_SECRET: str = "change-me"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TTL_MIN: int = 60
    JWT_REFRESH_TTL_DAYS: int = 14
    DEFAULT_ADMIN_USER: str = "admin"
    DEFAULT_ADMIN_PASSWORD: str = "admin"
    CORS_ORIGINS: str = "http://localhost:5173"

    # ----- Database -----
    DATABASE_URL: str = "sqlite+aiosqlite:///./xpulse.db"

    # ----- Cache -----
    CACHE_BACKEND: Literal["memory", "redis"] = "memory"
    REDIS_URL: str = "redis://localhost:6379/0"

    # ----- X (Twitter) -----
    X_BEARER_TOKEN: str = ""
    X_API_KEY: str = ""
    X_API_SECRET: str = ""
    X_ACCESS_TOKEN: str = ""
    X_ACCESS_SECRET: str = ""
    X_SOURCE_MODE: Literal["api", "scrape", "hybrid"] = "hybrid"
    X_MAX_WORKERS: int = 8
    X_RATE_SAFETY: float = 0.85
    X_STREAM_RECONNECT: int = 5

    # ----- Proxy -----
    PROXY_POOL_ENABLED: bool = False
    PROXY_LIST: str = ""
    PROXY_ROTATE_EVERY: int = 20
    PROXY_HEALTH_CHECK_INTERVAL: int = 300

    # ----- AI -----
    AI_ENABLED: bool = True
    AI_LITE_MODE: bool = False
    AI_DEVICE: Literal["auto", "cpu", "cuda"] = "auto"
    AI_MODELS_CACHE: str = "~/.cache/xpulse/models"
    OPENAI_API_KEY: str = ""
    ANTHROPIC_API_KEY: str = ""
    EMBEDDINGS_BACKEND: Literal["local", "openai"] = "local"
    EMBEDDINGS_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"
    SENTIMENT_MODEL: str = "cardiffnlp/twitter-xlm-roberta-base-sentiment"

    # ----- Export -----
    EXPORT_DIR: str = "./exports"
    EXPORT_MAX_ROWS: int = 500_000

    # ----- Twitter OAuth 2.0 -----
    X_CLIENT_ID: str = ""
    X_CLIENT_SECRET: str = ""
    X_CALLBACK_URL: str = "http://localhost:8000/api/twitter/callback"

    # ----- Scheduler -----
    SCHEDULER_ENABLED: bool = True

    # ---------- Computed ----------
    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def proxy_list(self) -> List[str]:
        return [p.strip() for p in self.PROXY_LIST.split(",") if p.strip()]

    @property
    def export_path(self) -> Path:
        p = Path(self.EXPORT_DIR).expanduser().resolve()
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def models_cache_path(self) -> Path:
        p = Path(self.AI_MODELS_CACHE).expanduser().resolve()
        p.mkdir(parents=True, exist_ok=True)
        return p

    @field_validator("JWT_SECRET")
    @classmethod
    def _warn_default_secret(cls, v: str) -> str:
        if v in ("change-me", "CHANGE_ME_GENERATE_A_LONG_RANDOM_STRING"):
            import warnings
            warnings.warn(
                "JWT_SECRET is using the default value — change it in .env!",
                stacklevel=2,
            )
        return v

    def assert_production_safety(self) -> None:
        """Call at startup in production to block insecure defaults."""
        if self.APP_ENV != "production":
            return
        errors: list[str] = []
        if self.JWT_SECRET in ("change-me", "CHANGE_ME_GENERATE_A_LONG_RANDOM_STRING") or len(self.JWT_SECRET) < 32:
            errors.append("JWT_SECRET must be at least 32 chars and not the default value")
        if self.DEFAULT_ADMIN_PASSWORD.lower() in ("admin", "password", "123456", ""):
            errors.append("DEFAULT_ADMIN_PASSWORD must not be a default/weak value in production")
        if errors:
            raise RuntimeError(
                "Security misconfiguration — refusing to start in production:\n"
                + "\n".join(f"  • {e}" for e in errors)
            )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings singleton."""
    return Settings()  # type: ignore[call-arg]


settings = get_settings()
