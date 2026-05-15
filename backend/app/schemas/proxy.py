from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class ProxyCreate(BaseModel):
    url: str = Field(..., examples=["http://user:pass@host:8080", "socks5://1.2.3.4:1080"])
    protocol: str = "http"


class ProxyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    url: str
    protocol: str
    is_active: bool
    score: float
    failures: int
    latency_ms: Optional[float] = None
    last_checked_at: Optional[datetime] = None
    created_at: datetime


class XAccountCreate(BaseModel):
    label: str
    bearer_token: Optional[str] = None
    api_key: Optional[str] = None
    api_secret: Optional[str] = None
    access_token: Optional[str] = None
    access_secret: Optional[str] = None


class XAccountOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    label: str
    is_active: bool
    rate_limit_remaining: int
    last_used_at: Optional[datetime] = None
    created_at: datetime
