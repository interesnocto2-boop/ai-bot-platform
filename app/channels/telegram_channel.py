"""
Telegram канал — подключает бота к платформе.
Один Telegram-бот может быть привязан к одному Bot на платформе.
"""
import logging
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from app.core.config import settings
from app.ai import llm_router, rag
from app.core.database import AsyncSessionLocal
from app.models.db_models import Bot, Message
from sqlalchemy import select

logger = logging.getLogger(__name__)

# bot_id платформы, к которому привязан этот Telegram бот
PLATFORM_BOT_ID: str | None = None


async def _get_platform_bot() -> Bot | None:
    async with AsyncSessionLocal() as db:
        if PLATFORM_BOT_ID:
            return await db.get(Bot, PLATFORM_BOT_ID)
        result = await db.execute(select(Bot).limit(1))
        return result.scalars().first()


async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    bot = await _get_platform_bot()
    name = bot.name if bot else "AI Assistant"
    await update.message.reply_text(
        f"👋 Привет! Я {name}.\n\nЗадайте мне любой вопрос — я отвечу с учётом базы знаний."
    )


async def cmd_clear(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("✅ История очищена. Начинаем заново!")


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    user_text = update.message.text or ""

    bot = await _get_platform_bot()
    if not bot:
        await update.message.reply_text("⚠️ Бот не настроен. Обратитесь к администратору.")
        return

    await update.message.chat.send_action("typing")

    context_chunk = rag.retrieve(bot.id, user_text)
    system = bot.system_prompt
    if context_chunk:
        system += f"\n\nКонтекст из базы знаний:\n\n{context_chunk}"

    async with AsyncSessionLocal() as db:
        history_result = await db.execute(
            select(Message)
            .where(Message.bot_id == bot.id, Message.user_id == user_id)
            .order_by(Message.created_at.desc())
            .limit(8)
        )
        history = list(reversed(history_result.scalars().all()))

    messages = [{"role": m.role, "content": m.content} for m in history]
    messages.append({"role": "user", "content": user_text})

    try:
        reply = await llm_router.chat(
            messages=messages,
            provider=bot.llm_provider,
            model=bot.llm_model,
            system=system,
        )
    except Exception as e:
        logger.error(f"LLM error: {e}")
        await update.message.reply_text("⚠️ Ошибка при обращении к AI. Попробуйте позже.")
        return

    async with AsyncSessionLocal() as db:
        db.add(Message(bot_id=bot.id, channel="telegram", user_id=user_id, role="user", content=user_text))
        db.add(Message(bot_id=bot.id, channel="telegram", user_id=user_id, role="assistant", content=reply))
        await db.commit()

    await update.message.reply_text(reply)


def build_telegram_app(bot_id: str | None = None) -> Application:
    global PLATFORM_BOT_ID
    PLATFORM_BOT_ID = bot_id

    app = Application.builder().token(settings.telegram_bot_token).build()
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("clear", cmd_clear))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    return app
