from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from app.core.database import get_db
from app.models.db_models import Bot
from app.ai import rag

router = APIRouter(prefix="/bots", tags=["bots"])


class BotCreate(BaseModel):
    name: str
    system_prompt: str = "You are a helpful assistant."
    llm_provider: str = "groq"
    llm_model: str = "llama-3.3-70b-versatile"
    mode: str = "agent"


class BotOut(BaseModel):
    id: str
    name: str
    system_prompt: str
    llm_provider: str
    llm_model: str
    mode: str

    model_config = {"from_attributes": True}


class QAPair(BaseModel):
    question: str
    answer: str


@router.post("/", response_model=BotOut)
async def create_bot(data: BotCreate, db: AsyncSession = Depends(get_db)):
    bot = Bot(**data.model_dump())
    db.add(bot)
    await db.commit()
    await db.refresh(bot)
    return bot


@router.get("/", response_model=list[BotOut])
async def list_bots(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Bot))
    return result.scalars().all()


@router.get("/{bot_id}", response_model=BotOut)
async def get_bot(bot_id: str, db: AsyncSession = Depends(get_db)):
    bot = await db.get(Bot, bot_id)
    if not bot:
        raise HTTPException(404, "Bot not found")
    return bot


@router.delete("/{bot_id}")
async def delete_bot(bot_id: str, db: AsyncSession = Depends(get_db)):
    bot = await db.get(Bot, bot_id)
    if not bot:
        raise HTTPException(404, "Bot not found")
    rag.delete_bot_knowledge(bot_id)
    await db.delete(bot)
    await db.commit()
    return {"ok": True}


@router.post("/{bot_id}/documents")
async def upload_document(bot_id: str, file: UploadFile = File(...), db: AsyncSession = Depends(get_db)):
    bot = await db.get(Bot, bot_id)
    if not bot:
        raise HTTPException(404, "Bot not found")
    content = await file.read()
    chunks = rag.add_document(bot_id, file.filename, content)
    return {"filename": file.filename, "chunks_indexed": chunks}


@router.post("/{bot_id}/qa")
async def add_qa(bot_id: str, pair: QAPair, db: AsyncSession = Depends(get_db)):
    bot = await db.get(Bot, bot_id)
    if not bot:
        raise HTTPException(404, "Bot not found")
    rag.add_qa(bot_id, pair.question, pair.answer)
    return {"ok": True}


@router.get("/{bot_id}/knowledge")
async def knowledge_sources(bot_id: str):
    return {"sources": rag.list_sources(bot_id)}
