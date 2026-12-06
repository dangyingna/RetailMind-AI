"""客户表。"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict
from sqlalchemy import BigInteger, DateTime, ForeignKey, Index, Integer, SmallInteger, String, UniqueConstraint, func, text
from sqlalchemy.orm import Mapped, mapped_column

from core.database import Base


class Customer(Base):
    """客户（会员）表。"""

    __tablename__ = "customer"
    __table_args__ = (
        UniqueConstraint("customer_no", name="uk_customer_customer_no"),
        Index("idx_customer_phone", "phone"),
        Index("idx_customer_store_id", "store_id"),
        {"comment": "客户表"},
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True, comment="主键")
    customer_no: Mapped[str] = mapped_column(String(32), nullable=False, comment="客户编号")
    name: Mapped[str] = mapped_column(String(64), nullable=False, comment="客户姓名")
    gender: Mapped[Optional[str]] = mapped_column(String(8), default=None, comment="male / female / unknown")
    phone: Mapped[Optional[str]] = mapped_column(String(20), default=None, comment="手机号")
    email: Mapped[Optional[str]] = mapped_column(String(128), default=None, comment="邮箱")
    member_level: Mapped[str] = mapped_column(
        String(16), nullable=False, server_default="normal", comment="会员等级 normal/silver/gold/platinum"
    )
    points: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"), comment="积分")
    store_id: Mapped[Optional[int]] = mapped_column(
        BigInteger, ForeignKey("store.id", name="fk_customer_store_id"), default=None, comment="归属门店"
    )
    register_at: Mapped[Optional[datetime]] = mapped_column(DateTime, default=None, comment="注册时间")
    status: Mapped[int] = mapped_column(SmallInteger, nullable=False, server_default=text("1"), comment="1 正常 / 0 停用")
    remark: Mapped[Optional[str]] = mapped_column(String(255), default=None, comment="备注")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )
    deleted: Mapped[int] = mapped_column(SmallInteger, nullable=False, server_default=text("0"), comment="软删除标记")


class CustomerCreate(BaseModel):
    customer_no: str
    name: str
    gender: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    member_level: str = "normal"
    store_id: Optional[int] = None


class CustomerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    customer_no: str
    name: str
    gender: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    member_level: str
    points: int
    store_id: Optional[int] = None
    status: int
    created_at: Optional[datetime] = None
