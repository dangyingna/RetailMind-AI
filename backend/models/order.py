"""订单主表 + 订单明细表。"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict
from sqlalchemy import (
    BigInteger,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    SmallInteger,
    String,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from core.database import Base


class Order(Base):
    """订单主表（表名用 orders，order 是 SQL 关键字）。"""

    __tablename__ = "orders"
    __table_args__ = (
        UniqueConstraint("order_no", name="uk_orders_order_no"),
        Index("idx_orders_customer_id", "customer_id"),
        Index("idx_orders_store_id", "store_id"),
        Index("idx_orders_status", "status"),
        Index("idx_orders_created_at", "created_at"),
        {"comment": "订单表"},
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True, comment="主键")
    order_no: Mapped[str] = mapped_column(String(32), nullable=False, comment="订单号")
    customer_id: Mapped[Optional[int]] = mapped_column(
        BigInteger, ForeignKey("customer.id", name="fk_orders_customer_id"), default=None, comment="客户"
    )
    store_id: Mapped[Optional[int]] = mapped_column(
        BigInteger, ForeignKey("store.id", name="fk_orders_store_id"), default=None, comment="下单门店"
    )
    total_amount: Mapped[float] = mapped_column(
        Numeric(12, 2), nullable=False, server_default=text("0.00"), comment="商品总额"
    )
    discount_amount: Mapped[float] = mapped_column(
        Numeric(12, 2), nullable=False, server_default=text("0.00"), comment="优惠金额"
    )
    pay_amount: Mapped[float] = mapped_column(
        Numeric(12, 2), nullable=False, server_default=text("0.00"), comment="实付金额"
    )
    pay_type: Mapped[str] = mapped_column(
        String(16), nullable=False, server_default="wechat", comment="wechat / alipay / cash / card"
    )
    status: Mapped[str] = mapped_column(
        String(16), nullable=False, server_default="pending", comment="pending / paid / shipped / completed / refunded / cancelled"
    )
    pay_at: Mapped[Optional[datetime]] = mapped_column(DateTime, default=None, comment="支付时间")
    remark: Mapped[Optional[str]] = mapped_column(String(255), default=None, comment="备注")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )
    deleted: Mapped[int] = mapped_column(SmallInteger, nullable=False, server_default=text("0"), comment="软删除标记")


class OrderItem(Base):
    """订单明细表。商品名称、编码做快照，商品改名不影响历史订单。"""

    __tablename__ = "order_item"
    __table_args__ = (
        Index("idx_order_item_order_id", "order_id"),
        Index("idx_order_item_goods_id", "goods_id"),
        {"comment": "订单明细表"},
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True, comment="主键")
    order_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("orders.id", name="fk_order_item_order_id", ondelete="CASCADE"),
        nullable=False,
        comment="订单",
    )
    goods_id: Mapped[Optional[int]] = mapped_column(
        BigInteger, ForeignKey("goods.id", name="fk_order_item_goods_id"), default=None, comment="商品"
    )
    goods_code: Mapped[str] = mapped_column(String(64), nullable=False, comment="商品编码（快照）")
    goods_name: Mapped[str] = mapped_column(String(200), nullable=False, comment="商品名称（快照）")
    quantity: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("1"), comment="数量")
    unit_price: Mapped[float] = mapped_column(
        Numeric(12, 2), nullable=False, server_default=text("0.00"), comment="成交单价"
    )
    amount: Mapped[float] = mapped_column(
        Numeric(12, 2), nullable=False, server_default=text("0.00"), comment="小计金额"
    )
    discount_amount: Mapped[float] = mapped_column(
        Numeric(12, 2), nullable=False, server_default=text("0.00"), comment="分摊优惠"
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )
    deleted: Mapped[int] = mapped_column(SmallInteger, nullable=False, server_default=text("0"), comment="软删除标记")


# ---------------- schema ----------------


class OrderItemCreate(BaseModel):
    goods_id: Optional[int] = None
    goods_code: str
    goods_name: str
    quantity: int = 1
    unit_price: float = 0
    amount: float = 0
    discount_amount: float = 0


class OrderCreate(BaseModel):
    order_no: str
    customer_id: Optional[int] = None
    store_id: Optional[int] = None
    pay_type: str = "wechat"
    items: list[OrderItemCreate] = []


class OrderItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    order_id: int
    goods_id: Optional[int] = None
    goods_code: str
    goods_name: str
    quantity: int
    unit_price: Optional[float] = None
    amount: Optional[float] = None


class OrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    order_no: str
    customer_id: Optional[int] = None
    store_id: Optional[int] = None
    total_amount: Optional[float] = None
    discount_amount: Optional[float] = None
    pay_amount: Optional[float] = None
    pay_type: str
    status: str
    created_at: Optional[datetime] = None
