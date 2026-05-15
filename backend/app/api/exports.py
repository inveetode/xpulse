"""Export router."""
from __future__ import annotations

from typing import Annotated, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import CurrentUser
from app.database import get_db
from app.models.post import Post
from app.services.exporter import export_posts

router = APIRouter()


class ExportRequest(BaseModel):
    format: Literal["csv", "json", "xlsx", "txt", "sqlite"] = "csv"
    saved_only: bool = False
    task_id: Optional[int] = None
    limit: int = 10_000


@router.post("")
async def export(
    req: ExportRequest,
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    stmt = select(Post).order_by(desc(Post.created_at)).limit(req.limit)
    if req.saved_only:
        stmt = stmt.where(Post.saved.is_(True))
    if req.task_id:
        stmt = stmt.where(Post.task_id == req.task_id)
    rows = (await db.execute(stmt)).scalars().all()
    if not rows:
        raise HTTPException(404, "No posts to export")
    path = export_posts(rows, req.format)
    return FileResponse(path, filename=path.name, media_type="application/octet-stream")
