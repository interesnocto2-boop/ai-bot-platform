# AI Bot Platform

Многоканальная SaaS-платформа для создания и управления AI-чат-ботами. Разработана с использованием vibecoding (Claude Code).

![Python](https://img.shields.io/badge/Python-3.11+-blue) ![FastAPI](https://img.shields.io/badge/FastAPI-0.115-green) ![LangGraph](https://img.shields.io/badge/LangGraph-latest-purple) ![License](https://img.shields.io/badge/license-MIT-orange)

## Что умеет

- **Multi-LLM роутер** — Claude (Anthropic), OpenAI GPT-4o, Groq (Llama 3.3, бесплатно)
- **LangGraph агент** — intent detection + специализированные агенты (консультант, продажи, поддержка, код, дизайн)
- **RAG база знаний** — загрузка PDF/DOCX/TXT, Q&A пары, векторный поиск (ChromaDB)
- **Telegram канал** — полноценный бот с историей и RAG
- **Веб-чат** — встраиваемый интерфейс
- **Auth** — JWT токены, роли admin/client
- **REST API** — полная документация на `/docs`
- **Мультитенантность** — каждый клиент управляет своими ботами

## Стек

| Компонент | Технология |
|-----------|-----------|
| Backend | FastAPI (Python 3.11+) |
| AI Engine | LangGraph + Groq (Llama 3.3 70b) |
| LLM провайдеры | Anthropic Claude, OpenAI, Groq |
| RAG | ChromaDB + sentence-transformers |
| База данных | SQLite (async) → PostgreSQL ready |
| Auth | JWT (python-jose) + bcrypt |
| Telegram | python-telegram-bot v22 |
| Frontend | Vanilla JS + CSS Grid (без зависимостей) |

## Быстрый старт

```bash
git clone https://github.com/interesnocto2-boop/ai-bot-platform
cd ai-bot-platform

python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# Вставь GROQ_API_KEY (бесплатно: console.groq.com)

python run.py
# → http://localhost:8080
```

## Архитектура LangGraph агента

```
Входящее сообщение
        ↓
  detect_intent (Llama 3.1 8b — быстрая модель)
        ↓
   ┌────┴────┐
consult  code  design  sales  support
        ↓
  respond (Llama 3.3 70b — умная модель)
        ↓
  Ответ + тег intent
```

## API эндпоинты

```
POST /api/auth/register     — регистрация
POST /api/auth/login        — вход
GET  /api/bots/             — список ботов
POST /api/bots/             — создать бота
POST /api/bots/{id}/documents — загрузить документ в RAG
POST /api/bots/{id}/qa      — добавить Q&A пару
POST /api/chat/{id}         — отправить сообщение
GET  /api/chat/{id}/stats   — статистика бота
GET  /api/admin/stats       — общая статистика (admin)
```

## Конфигурация .env

```env
ANTHROPIC_API_KEY=sk-ant-...   # опционально
OPENAI_API_KEY=sk-...          # опционально
GROQ_API_KEY=gsk_...           # бесплатно на console.groq.com
TELEGRAM_BOT_TOKEN=...         # опционально
```

## Режимы бота

- **agent** — LangGraph оркестратор, определяет intent и роутит к нужному агенту
- **simple** — прямой вызов LLM без дополнительной обработки

---

Разработано в **Studio AS** — Full-stack AI разработка.
Telegram: [@asai177](https://t.me/asai177)
