"""Search router — kicks off parsing tasks."""
from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import CurrentUser
from app.database import get_db
from app.models.task import Task, TaskStatus
from app.schemas.filters import SearchFilters
from app.schemas.task import TaskOut
from app.services.parser import run_search
from app.services.queue import job_queue

router = APIRouter()


@router.post("", response_model=TaskOut)
async def start_search(
    filters: SearchFilters,
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> TaskOut:
    """Create and enqueue a parsing task."""
    task = Task(
        name=f"search:{filters.to_x_query()[:80]}",
        status=TaskStatus.PENDING,
        params=filters.model_dump(mode="json"),
    )
    db.add(task)
    await db.commit()
    await db.refresh(task)
    await job_queue.enqueue(run_search, task.id, filters, name=f"search-{task.id}")
    return TaskOut.model_validate(task)
