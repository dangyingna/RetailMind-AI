"""门店表。"""

from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict
from sqlalchemy import BigInteger, Date, DateTime, Index, SmallInteger, String, UniqueConstraint, func, text
from sqlalchemy.orm import Mapped, mapped_column

from core.database import Base


class Store(Base):
    """门店表。

    manager_id 只存 sys_user.id，不加外键约束：sys_user.store_id 已经指向本表，
    两个表互相外键会形成循环依赖，建表顺序会死锁。
    """

    __tablename__ = "store"
    __table_args__ = (
        UniqueConstraint("store_code", name="uk_store_store_code"),
        Index("idx_store_city", "city"),
        {"comment": "门店表"},
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True, comment="主键")
    store_code: Mapped[str] = mapped_column(String(32), nullable=False, comment="门店编码")
    store_name: Mapped[str] = mapped_column(String(100), nullable=False, comment="门店名称")
    province: Mapped[Optional[str]] = mapped_column(String(32), default=None, comment="省")
    city: Mapped[Optional[str]] = mapped_column(String(32), default=None, comment="市")
    address: Mapped[Optional[str]] = mapped_column(String(255), default=None, comment="详细地址")
    manager_id: Mapped[Optional[int]] = mapped_column(BigInteger, default=None, comment="店长用户ID（逻辑关联 sys_user.id）")
    manager_name: Mapped[Optional[str]] = mapped_column(String(64), default=None, comment="店长姓名")
    phone: Mapped[Optional[str]] = mapped_column(String(20), default=None, comment="门店电话")
    status: Mapped[int] = mapped_column(SmallInteger, nullable=False, server_default=text("1"), comment="1 营业 / 0 停业")
    opened_at: Mapped[Optional[date]] = mapped_column(Date, default=None, comment="开业日期")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )
    deleted: Mapped[int] = mapped_column(SmallInteger, nullable=False, server_default=text("0"), comment="软删除标记")


class StoreCreate(BaseModel):
    store_code: str
    store_name: str
    province: Optional[str] = None
    city: Optional[str] = None
    address: Optional[str] = None
    manager_name: Optional[str] = None
    phone: Optional[str] = None


class StoreOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    store_code: str
    store_name: str
    province: Optional[str] = None
    city: Optional[str] = None
    address: Optional[str] = None
    manager_name: Optional[str] = None
    phone: Optional[str] = None
    status: int
    opened_at: Optional[date] = None
    created_at: Optional[datetime] = None
