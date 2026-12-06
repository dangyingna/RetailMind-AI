"""AI 调用日志表：每次调大模型都记一条，用于 token 统计和用量监控。"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict
from sqlalchemy import BigInteger, DateTime, ForeignKey, Index, Integer, Numeric, SmallInteger, String, func, text
from sqlalchemy.orm import Mapped, mapped_column

from core.database import Base


class AiCallLog(Base):
    __tablename__ = "ai_call_log"
    __table_args__ = (
        Index("idx_ai_call_log_user_id", "user_id"),
        Index("idx_ai_call_log_scene", "scene"),
        Index("idx_ai_call_log_model_name", "model_name"),
        Index("idx_ai_call_log_created_at", "created_at"),
        {"comment": "AI 调用日志表"},
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True, comment="主键")
    request_id: Mapped[Optional[str]] = mapped_column(String(64), default=None, comment="请求追踪ID")
    user_id: Mapped[Optional[int]] = mapped_column(
        BigInteger, ForeignKey("sys_user.id", name="fk_ai_call_log_user_id"), default=None, comment="调用人"
    )
    scene: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default="chat", comment="chat / rag / nl2sql / agent"
    )
    provider: Mapped[str] = mapped_column(String(32), nullable=False, server_default="deepseek", comment="模型提供方")
    model_name: Mapped[str] = mapped_column(String(64), nullable=False, server_default="", comment="模型名称")
    prompt_tokens: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"), comment="输入 token")
    completion_tokens: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"), comment="输出 token")
    total_tokens: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"), comment="总 token")
    cost_amount: Mapped[float] = mapped_column(
        Numeric(12, 6), nullable=False, server_default=text("0.000000"), comment="预估费用（元）"
    )
    latency_ms: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"), comment="耗时（毫秒）")
    success: Mapped[int] = mapped_column(SmallInteger, nullable=False, server_default=text("1"), comment="1 成功 / 0 失败")
    error_msg: Mapped[Optional[str]] = mapped_column(String(500), default=None, comment="失败原因")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    deleted: Mapped[int] = mapped_column(SmallInteger, nullable=False, server_default=text("0"), comment="软删除标记")


class AiCallLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    request_id: Optional[str] = None
    user_id: Optional[int] = None
    scene: str
    provider: str
    model_name: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    cost_amount: Optional[float] = None
    latency_ms: int
    success: int
    error_msg: Optional[str] = None
    created_at: Optional[datetime] = None
