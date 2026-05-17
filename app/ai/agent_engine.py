"""
LangGraph multi-agent engine — адаптирован из проекта Studio AS agents.
Оркестратор определяет intent и роутит к специализированному агенту.
"""
from typing import Annotated, TypedDict
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from groq import AsyncGroq
from app.core.config import settings

_groq = AsyncGroq(api_key=settings.groq_api_key)

FAST_MODEL = "llama-3.1-8b-instant"
SMART_MODEL = "llama-3.3-70b-versatile"

INTENTS = {
    "code": "разработка, код, программирование, API, баг, ошибка",
    "design": "дизайн, UI, UX, интерфейс, экран, макет",
    "consult": "вопрос, консультация, информация, помощь, объяснение",
    "sales": "цена, стоимость, купить, заказать, услуга, тариф",
    "support": "проблема, не работает, ошибка, поддержка, починить",
}

AGENT_PROMPTS = {
    "code": (
        "Ты опытный full-stack разработчик (Python, FastAPI, React Native, AI). "
        "Отвечаешь чётко: объясняешь проблему, даёшь рабочий код, указываешь на подводные камни."
    ),
    "design": (
        "Ты UX/UI дизайнер. Помогаешь с структурой интерфейсов, user flow, "
        "компонентами. Даёшь конкретные рекомендации с примерами."
    ),
    "consult": (
        "Ты полезный AI-ассистент. Отвечаешь кратко и по делу. "
        "Если нужна дополнительная информация — уточняешь."
    ),
    "sales": (
        "Ты менеджер по продажам Studio AS. Помогаешь клиенту выбрать услугу, "
        "объясняешь ценность, предлагаешь следующий шаг (созвон, ТЗ, демо)."
    ),
    "support": (
        "Ты специалист техподдержки. Выясняешь суть проблемы шаг за шагом, "
        "предлагаешь решения, эскалируешь если не можешь помочь."
    ),
}


class AgentState(TypedDict):
    messages: Annotated[list, add_messages]
    session_id: str
    system_prompt: str
    intent: str
    response: str


async def detect_intent_node(state: AgentState) -> AgentState:
    last = state["messages"][-1].content if state["messages"] else ""
    intent_list = "\n".join(f"{k} — {v}" for k, v in INTENTS.items())
    resp = await _groq.chat.completions.create(
        model=FAST_MODEL,
        max_tokens=5,
        messages=[
            {"role": "system", "content": f"Определи intent одним словом из: {', '.join(INTENTS)}.\nПравила:\n{intent_list}\nОтвечай ТОЛЬКО одним словом."},
            {"role": "user", "content": last},
        ],
    )
    intent = resp.choices[0].message.content.strip().lower()
    if intent not in INTENTS:
        intent = "consult"
    return {**state, "intent": intent}


async def agent_node(state: AgentState) -> AgentState:
    intent = state.get("intent", "consult")
    base_prompt = AGENT_PROMPTS.get(intent, AGENT_PROMPTS["consult"])

    # Если у бота есть свой системный промпт — добавляем его контекст
    system = base_prompt
    if state.get("system_prompt") and state["system_prompt"] != "You are a helpful assistant.":
        system = f"{state['system_prompt']}\n\n{base_prompt}"

    api_messages = []
    for m in state["messages"]:
        role = m.type if hasattr(m, "type") else getattr(m, "role", "user")
        content = m.content if hasattr(m, "content") else str(m)
        if role in ("human", "user"):
            role = "user"
        elif role in ("ai", "assistant"):
            role = "assistant"
        else:
            continue  # пропускаем system/tool сообщения
        api_messages.append({"role": role, "content": content})

    resp = await _groq.chat.completions.create(
        model=SMART_MODEL,
        max_tokens=1024,
        messages=[{"role": "system", "content": system}] + api_messages,
    )
    return {**state, "response": resp.choices[0].message.content}


def _build_graph():
    g = StateGraph(AgentState)
    g.add_node("detect_intent", detect_intent_node)
    g.add_node("respond", agent_node)
    g.set_entry_point("detect_intent")
    g.add_edge("detect_intent", "respond")
    g.add_edge("respond", END)
    return g.compile()


_graph = _build_graph()


async def run_agent(
    messages: list[dict],
    session_id: str = "default",
    system_prompt: str = "",
    context: str = "",
) -> tuple[str, str]:
    """Запускает агента. Возвращает (ответ, определённый intent)."""
    from langchain_core.messages import HumanMessage, AIMessage

    lc_messages = []
    for m in messages:
        if m["role"] == "user":
            lc_messages.append(HumanMessage(content=m["content"]))
        elif m["role"] == "assistant":
            lc_messages.append(AIMessage(content=m["content"]))

    # Добавляем RAG-контекст к последнему сообщению если есть
    if context and lc_messages:
        last = lc_messages[-1]
        lc_messages[-1] = HumanMessage(
            content=f"{last.content}\n\n[Контекст из базы знаний]\n{context}"
        )

    state = AgentState(
        messages=lc_messages,
        session_id=session_id,
        system_prompt=system_prompt,
        intent="",
        response="",
    )
    result = await _graph.ainvoke(state)
    return result["response"], result.get("intent", "consult")
