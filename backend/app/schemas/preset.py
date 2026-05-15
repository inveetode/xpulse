from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.filters import SearchFilters


class PresetBase(BaseModel):
    name: str = Field(min_length=1, max_length=128)
    description: Optional[str] = Field(default=None, max_length=512)
    filters: SearchFilters
    alert_enabled: bool = False
    schedule_cron: Optional[str] = Field(default=None, max_length=64)


class PresetCreate(PresetBase):
    pass


class PresetUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    filters: Optional[SearchFilters] = None
    alert_enabled: Optional[bool] = None
    schedule_cron: Optional[str] = None


class PresetOut(PresetBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime
    updated_at: datetime
