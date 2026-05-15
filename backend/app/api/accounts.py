"""X accounts CRUD."""
from __future__ import annotations

from typing import Annotated, List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import CurrentUser
from app.database import get_db
from app.models.account import XAccount
from app.schemas.proxy import XAccountCreate, XAccountOut

router = APIRouter()


def _require_admin(user: CurrentUser) -> None:
    if not user.is_admin:
        raise HTTPException(403, "Admin only")


@router.get("", response_model=List[XAccountOut])
async def list_accounts(
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> List[XAccountOut]:
    _require_admin(user)
    rows = (await db.execute(select(XAccount).order_by(desc(XAccount.created_at)))).scalars().all()
    return [XAccountOut.model_validate(r) for r in rows]


@router.post("", response_model=XAccountOut)
async def create_account(
    payload: XAccountCreate,
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> XAccountOut:
    _require_admin(user)
    acc = XAccount(**payload.model_dump())
    db.add(acc)
    await db.commit()
    await db.refresh(acc)
    return XAccountOut.model_validate(acc)


@router.delete("/{account_id}")
async def delete_account(
    account_id: int,
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict:
    _require_admin(user)
    acc = await db.get(XAccount, account_id)
    if not acc:
        raise HTTPException(404, "Account not found")
    await db.delete(acc)
    await db.commit()
    return {"deleted": account_id}
