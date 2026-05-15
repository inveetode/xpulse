"""Proxy CRUD + health-check."""
from __future__ import annotations

from typing import Annotated, List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import CurrentUser
from app.database import get_db
from app.models.proxy import Proxy
from app.schemas.proxy import ProxyCreate, ProxyOut
from app.services.proxy_pool import proxy_pool

router = APIRouter()


@router.get("", response_model=List[ProxyOut])
async def list_proxies(
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> List[ProxyOut]:
    rows = (await db.execute(select(Proxy).order_by(desc(Proxy.score)))).scalars().all()
    return [ProxyOut.model_validate(r) for r in rows]


@router.post("", response_model=ProxyOut)
async def add_proxy(
    payload: ProxyCreate,
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ProxyOut:
    proxy = Proxy(url=payload.url, protocol=payload.protocol)
    db.add(proxy)
    await db.commit()
    await db.refresh(proxy)
    await proxy_pool.add(payload.url)
    return ProxyOut.model_validate(proxy)


@router.delete("/{proxy_id}")
async def remove_proxy(
    proxy_id: int,
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict:
    proxy = await db.get(Proxy, proxy_id)
    if not proxy:
        raise HTTPException(404, "Proxy not found")
    await proxy_pool.remove(proxy.url)
    await db.delete(proxy)
    await db.commit()
    return {"deleted": proxy_id}


@router.post("/test")
async def health_check(user: CurrentUser) -> dict:
    await proxy_pool.health_check()
    return {"status": "ok"}
