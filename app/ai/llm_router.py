"""
Multi-LLM router — единая точка входа для всех провайдеров.
Добавить новый провайдер: реализовать _call_<name> и добавить в PROVIDERS.
"""
from typing import AsyncIterator
import anthropic
import openai
from app.core.config import settings


PROVIDERS = {
    "claude": {
        "models": ["claude-haiku-4-5-20251001", "claude-sonnet-4-6", "claude-opus-4-7"],
        "default": "claude-haiku-4-5-20251001",
    },
    "openai": {
        "models": ["gpt-4o-mini", "gpt-4o"],
        "default": "gpt-4o-mini",
    },
    "groq": {
        "models": ["llama-3.3-70b-versatile", "llama-3.1-8b-instant", "mixtral-8x7b-32768"],
        "default": "llama-3.3-70b-versatile",
    },
}


async def chat(
    messages: list[dict],
    provider: str | None = None,
    model: str | None = None,
    system: str = "You are a helpful assistant.",
    max_tokens: int = 1024,
    temperature: float = 0.7,
) -> str:
    provider = provider or settings.default_llm_provider
    model = model or PROVIDERS.get(provider, {}).get("default", settings.default_model)

    if provider == "claude":
        return await _call_claude(messages, model, system, max_tokens, temperature)
    elif provider == "openai":
        return await _call_openai(messages, model, system, max_tokens, temperature)
    elif provider == "groq":
        return await _call_groq(messages, model, system, max_tokens, temperature)
    else:
        raise ValueError(f"Unknown provider: {provider}")


async def _call_claude(messages, model, system, max_tokens, temperature) -> str:
    client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)
    response = await client.messages.create(
        model=model,
        max_tokens=max_tokens,
        temperature=temperature,
        system=system,
        messages=messages,
    )
    return response.content[0].text


async def _call_groq(messages, model, system, max_tokens, temperature) -> str:
    from groq import AsyncGroq
    client = AsyncGroq(api_key=settings.groq_api_key)
    all_messages = [{"role": "system", "content": system}] + messages
    response = await client.chat.completions.create(
        model=model,
        messages=all_messages,
        max_tokens=max_tokens,
        temperature=temperature,
    )
    return response.choices[0].message.content


async def _call_openai(messages, model, system, max_tokens, temperature) -> str:
    client = openai.AsyncOpenAI(api_key=settings.openai_api_key)
    all_messages = [{"role": "system", "content": system}] + messages
    response = await client.chat.completions.create(
        model=model,
        messages=all_messages,
        max_tokens=max_tokens,
        temperature=temperature,
    )
    return response.choices[0].message.content


def list_providers() -> dict:
    return PROVIDERS
