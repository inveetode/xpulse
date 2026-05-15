"""Preset CRUD."""
from __future__ import annotations

from typing import Annotated, List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import CurrentUser
from app.database import get_db
from app.models.preset import Preset
from app.schemas.preset import PresetCreate, PresetOut, PresetUpdate

router = APIRouter()


@router.get("", response_model=List[PresetOut])
async def list_presets(
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> List[PresetOut]:
    rows = (await db.execute(select(Preset).order_by(desc(Preset.updated_at)))).scalars().all()
    return [PresetOut.model_validate(r) for r in rows]


@router.post("", response_model=PresetOut)
async def create_preset(
    payload: PresetCreate,
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> PresetOut:
    preset = Preset(
        name=payload.name,
        description=payload.description,
        filters=payload.filters.model_dump(mode="json"),
        alert_enabled=payload.alert_enabled,
        schedule_cron=payload.schedule_cron,
    )
    db.add(preset)
    await db.commit()
    await db.refresh(preset)
    return PresetOut.model_validate(preset)


@router.put("/{preset_id}", response_model=PresetOut)
async def update_preset(
    preset_id: int,
    payload: PresetUpdate,
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> PresetOut:
    preset = await db.get(Preset, preset_id)
    if not preset:
        raise HTTPException(404, "Preset not found")
    if payload.name is not None:
        preset.name = payload.name
    if payload.description is not None:
        preset.description = payload.description
    if payload.filters is not None:
        preset.filters = payload.filters.model_dump(mode="json")
    if payload.alert_enabled is not None:
        preset.alert_enabled = payload.alert_enabled
    if payload.schedule_cron is not None:
        preset.schedule_cron = payload.schedule_cron
    await db.commit()
    await db.refresh(preset)
    return PresetOut.model_validate(preset)


@router.delete("/{preset_id}")
async def delete_preset(
    preset_id: int,
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict:
    preset = await db.get(Preset, preset_id)
    if not preset:
        raise HTTPException(404, "Preset not found")
    await db.delete(preset)
    await db.commit()
    return {"deleted": preset_id}
