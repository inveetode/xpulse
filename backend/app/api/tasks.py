"""Task management."""
from __future__ import annotations

from typing import Annotated, List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import CurrentUser
from app.database import get_db
from app.models.task import Task, TaskStatus
from app.schemas.task import TaskOut

router = APIRouter()


@router.get("", response_model=List[TaskOut])
async def list_tasks(
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
    limit: int = 100,
) -> List[TaskOut]:
    rows = (await db.execute(select(Task).order_by(desc(Task.created_at)).limit(limit))).scalars().all()
    return [TaskOut.model_validate(r) for r in rows]


@router.get("/{task_id}", response_model=TaskOut)
async def get_task(
    task_id: int,
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> TaskOut:
    t = await db.get(Task, task_id)
    if not t:
        raise HTTPException(404, "Task not found")
    return TaskOut.model_validate(t)


@router.delete("/{task_id}", response_model=TaskOut)
async def cancel_task(
    task_id: int,
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> TaskOut:
    t = await db.get(Task, task_id)
    if not t:
        raise HTTPException(404, "Task not found")
    if t.status in (TaskStatus.COMPLETED, TaskStatus.CANCELLED):
        return TaskOut.model_validate(t)
    t.status = TaskStatus.CANCELLED
    await db.commit()
    await db.refresh(t)
    return TaskOut.model_validate(t)
