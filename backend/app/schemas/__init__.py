"""Pydantic schemas."""
from app.schemas.auth import LoginRequest, TokenPair, UserOut
from app.schemas.common import PageMeta, Paginated
from app.schemas.filters import SearchFilters
from app.schemas.post import PostOut
from app.schemas.preset import PresetCreate, PresetOut, PresetUpdate
from app.schemas.proxy import ProxyCreate, ProxyOut
from app.schemas.task import TaskCreate, TaskOut, TaskUpdate

__all__ = [
    "LoginRequest",
    "TokenPair",
    "UserOut",
    "PageMeta",
    "Paginated",
    "SearchFilters",
    "PostOut",
    "PresetCreate",
    "PresetOut",
    "PresetUpdate",
    "ProxyCreate",
    "ProxyOut",
    "TaskCreate",
    "TaskOut",
    "TaskUpdate",
]
