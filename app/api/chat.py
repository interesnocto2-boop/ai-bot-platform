from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from pydantic import BaseModel
from app.core.database import get_db
from app.models.db_models import Bot, Message
from app.ai import llm_router, rag

router = APIRouter(prefix="/chat", tags=["chat"])


class ChatRequest(BaseModel):
    message: str
    user_id: str = "web_user"
    channel: str = "api"


class ChatResponse(BaseModel):
    reply: str
    context_used: bool
    intent: str = ""
    mode: str = "simple"


@router.post("/{bot_id}", response_model=ChatResponse)
async def chat(bot_id: str, req: ChatRequest, db: AsyncSession = Depends(get_db)):
    bot = await db.get(Bot, bot_id)
    if not bot:
        raise HTTPException(404, "Bot not found")

    history_result = await db.execute(
        select(Message)
        .where(Message.bot_id == bot_id, Message.user_id == req.user_id)
        .order_by(Message.created_at.desc())
        .limit(10)
    )
    history = list(reversed(history_result.scalars().all()))
    messages = [{"role": m.role, "content": m.content} for m in history]
    messages.append({"role": "user", "content": req.message})

    context = rag.retrieve(bot_id, req.message)
    context_used = bool(context)
    intent = ""

    try:
        if bot.mode == "agent":
            from app.ai.agent_engine import run_agent
            reply, intent = await run_agent(
                messages=messages,
                session_id=f"{bot_id}:{req.user_id}",
                system_prompt=bot.system_prompt,
                context=context,
            )
        else:
            system = bot.system_prompt
            if context:
                system += f"\n\nКонтекст из базы знаний:\n\n{context}"
            reply = await llm_router.chat(
                messages=messages,
                provider=bot.llm_provider,
                model=bot.llm_model,
                system=system,
            )
    except Exception as e:
        raise HTTPException(503, detail=f"AI error: {str(e)}")

    db.add(Message(bot_id=bot_id, channel=req.channel, user_id=req.user_id, role="user", content=req.message))
    db.add(Message(bot_id=bot_id, channel=req.channel, user_id=req.user_id, role="assistant", content=reply))
    await db.commit()

    return ChatResponse(reply=reply, context_used=context_used, intent=intent, mode=bot.mode)


@router.get("/{bot_id}/history")
async def history(bot_id: str, user_id: str = "web_user", limit: int = 20, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Message)
        .where(Message.bot_id == bot_id, Message.user_id == user_id)
        .order_by(Message.created_at.desc())
        .limit(limit)
    )
    msgs = list(reversed(result.scalars().all()))
    return [{"role": m.role, "content": m.content, "channel": m.channel} for m in msgs]


@router.get("/{bot_id}/stats")
async def bot_stats(bot_id: str, db: AsyncSession = Depends(get_db)):
    total = await db.scalar(select(func.count()).where(Message.bot_id == bot_id))
    users = await db.scalar(
        select(func.count(Message.user_id.distinct())).where(Message.bot_id == bot_id)
    )
    channels = await db.execute(
        select(Message.channel, func.count().label("cnt"))
        .where(Message.bot_id == bot_id)
        .group_by(Message.channel)
    )
    return {
        "total_messages": total,
        "unique_users": users,
        "by_channel": {row.channel: row.cnt for row in channels},
    }
