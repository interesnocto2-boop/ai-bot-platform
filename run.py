#!/usr/bin/env python3
"""
Запуск: python run.py
Telegram бот запускается вместе с API если задан TELEGRAM_BOT_TOKEN.
"""
import asyncio
import threading
import uvicorn
from app.core.config import settings


def run_api():
    uvicorn.run("app.main:app", host="0.0.0.0", port=8080, reload=False)


async def run_telegram():
    from app.channels.telegram_channel import build_telegram_app
    tg_app = build_telegram_app()
    await tg_app.initialize()
    await tg_app.start()
    print("✅ Telegram бот запущен")
    await tg_app.updater.start_polling(drop_pending_updates=True)
    await asyncio.Event().wait()


if __name__ == "__main__":
    print(f"🚀 Запускаем {settings.app_name}")
    print("🌐 API: http://localhost:8080")
    print("📖 Docs: http://localhost:8080/docs")

    # Telegram запускается отдельно: python -m app.channels.telegram_channel
    # if settings.telegram_bot_token:
    #     t = threading.Thread(target=lambda: asyncio.run(run_telegram()), daemon=True)
    #     t.start()

    run_api()
