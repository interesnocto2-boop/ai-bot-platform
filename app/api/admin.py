from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.core.database import get_db
from app.core.auth import require_admin
from app.models.db_models import User, Bot, Message

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/stats")
async def platform_stats(db: AsyncSession = Depends(get_db), _=Depends(require_admin)):
    users = await db.scalar(select(func.count()).select_from(User))
    bots = await db.scalar(select(func.count()).select_from(Bot))
    messages = await db.scalar(select(func.count()).select_from(Message))
    return {"users": users, "bots": bots, "messages": messages}


@router.get("/users")
async def list_users(db: AsyncSession = Depends(get_db), _=Depends(require_admin)):
    result = await db.execute(select(User))
    users = result.scalars().all()
    out = []
    for u in users:
        bots_count = await db.scalar(select(func.count()).where(Bot.owner_id == u.id))
        out.append({"id": u.id, "email": u.email, "role": u.role, "bots": bots_count})
    return out


@router.get("/bots")
async def list_all_bots(db: AsyncSession = Depends(get_db), _=Depends(require_admin)):
    result = await db.execute(select(Bot))
    bots = result.scalars().all()
    out = []
    for b in bots:
        msg_count = await db.scalar(select(func.count()).where(Message.bot_id == b.id))
        out.append({
            "id": b.id, "name": b.name,
            "mode": b.mode, "provider": b.llm_provider,
            "messages": msg_count, "owner_id": b.owner_id,
        })
    return out
