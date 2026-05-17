from typing import Optional
from sqlalchemy import String, Text, DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base
import uuid


def new_id() -> str:
    return str(uuid.uuid4())


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    email: Mapped[str] = mapped_column(String(200), unique=True)
    password_hash: Mapped[str] = mapped_column(String(200))
    role: Mapped[str] = mapped_column(String(20), default="client")  # admin | client
    created_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now())

    bots: Mapped[list["Bot"]] = relationship(back_populates="owner", cascade="all, delete")


class Bot(Base):
    __tablename__ = "bots"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    owner_id: Mapped[Optional[str]] = mapped_column(ForeignKey("users.id"), nullable=True)
    name: Mapped[str] = mapped_column(String(100))
    system_prompt: Mapped[str] = mapped_column(Text, default="You are a helpful assistant.")
    llm_provider: Mapped[str] = mapped_column(String(50), default="groq")
    llm_model: Mapped[str] = mapped_column(String(100), default="llama-3.3-70b-versatile")
    mode: Mapped[str] = mapped_column(String(20), default="agent")  # agent | simple
    created_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now())

    owner: Mapped[Optional["User"]] = relationship(back_populates="bots")
    messages: Mapped[list["Message"]] = relationship(back_populates="bot", cascade="all, delete")


class Message(Base):
    __tablename__ = "messages"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    bot_id: Mapped[str] = mapped_column(ForeignKey("bots.id"))
    channel: Mapped[str] = mapped_column(String(50))  # telegram, web, api
    user_id: Mapped[str] = mapped_column(String(100))
    role: Mapped[str] = mapped_column(String(20))  # user / assistant
    content: Mapped[str] = mapped_column(Text)
    created_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now())

    bot: Mapped["Bot"] = relationship(back_populates="messages")
