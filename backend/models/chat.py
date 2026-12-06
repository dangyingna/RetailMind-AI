"""对话记录表：RAG 聊天的一问一答、引用的知识库、token 统计。"""

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict
from sqlalchemy import JSON, BigInteger, DateTime, ForeignKey, Index, Integer, SmallInteger, String, Text, func, text
from sqlalchemy.orm import Mapped, mapped_column

from core.database import Base


class ChatHistory(Base):
    __tablename__ = "chat_history"
    __table_args__ = (
        Index("idx_chat_history_session_id", "session_id"),
        Index("idx_chat_history_user_id", "user_id"),
        Index("idx_chat_history_kb_id", "kb_id"),
        Index("idx_chat_history_created_at", "created_at"),
        {"comment": "RAG 对话记录表"},
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True, comment="主键")
    session_id: Mapped[str] = mapped_column(String(64), nullable=False, comment="会话ID，同一次对话相同")
    session_title: Mapped[Optional[str]] = mapped_column(String(200), default=None, comment="会话标题，默认取首个问题")
    user_id: Mapped[Optional[int]] = mapped_column(
        BigInteger, ForeignKey("sys_user.id", name="fk_chat_history_user_id"), default=None, comment="提问用户"
    )
    kb_id: Mapped[Optional[int]] = mapped_column(
        BigInteger, ForeignKey("knowledge_base.id", name="fk_chat_history_kb_id"), default=None, comment="使用哪个知识库"
    )
    question: Mapped[str] = mapped_column(Text, nullable=False, comment="用户问题")
    answer: Mapped[Optional[str]] = mapped_column(Text, default=None, comment="模型回答")
    reference_json: Mapped[Optional[Any]] = mapped_column(JSON, default=None, comment="召回的知识片段（JSON）")
    model_name: Mapped[Optional[str]] = mapped_column(String(64), default=None, comment="使用的模型")
    prompt_tokens: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    completion_tokens: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    total_tokens: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    latency_ms: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"), comment="响应耗时（毫秒）")
    feedback: Mapped[int] = mapped_column(
        SmallInteger, nullable=False, server_default=text("0"), comment="用户反馈：0 未评价 / 1 有用 / -1 无用"
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    deleted: Mapped[int] = mapped_column(SmallInteger, nullable=False, server_default=text("0"), comment="软删除标记")


class ChatHistoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    session_id: str
    session_title: Optional[str] = None
    user_id: Optional[int] = None
    kb_id: Optional[int] = None
    question: str
    answer: Optional[str] = None
    model_name: Optional[str] = None
    total_tokens: int
    latency_ms: int
    feedback: int
    created_at: Optional[datetime] = None
