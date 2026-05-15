from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from app.models.task import TaskStatus
from app.schemas.filters import SearchFilters


class TaskCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    filters: SearchFilters
    stream: bool = Field(default=False, description="If true, push results via WebSocket as they arrive.")


class TaskUpdate(BaseModel):
    status: Optional[TaskStatus] = None


class TaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    status: TaskStatus
    progress: float
    posts_found: int
    params: dict
    error: Optional[str] = None
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None
    created_at: datetime
