"""库存表 + 库存变动流水表。"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import (
    BigInteger,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    String,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from core.database import Base


class Inventory(Base):
    __tablename__ = "inventory"
    __table_args__ = (
        UniqueConstraint("goods_id", "store_id", name="uk_inventory_goods_store"),
        Index("idx_inventory_store_id", "store_id"),
        {"comment": "门店库存表"},
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True, comment="主键")
    goods_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("goods.id", name="fk_inventory_goods_id"), nullable=False, comment="商品"
    )
    store_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("store.id", name="fk_inventory_store_id"), nullable=False, comment="门店"
    )
    quantity: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"), comment="当前库存")
    safety_stock: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"), comment="安全库存")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )
    deleted: Mapped[int] = mapped_column(SmallInteger, nullable=False, server_default=text("0"), comment="软删除标记")


class InventoryCreate(BaseModel):
    goods_id: int
    store_id: int
    quantity: int = Field(default=0, ge=0, description="入库数量，正数")
    safety_stock: int = Field(default=0, ge=0, description="安全库存")


class InventoryAdjust(BaseModel):
    goods_id: int
    store_id: int
    change: int = Field(description="正数入库，负数出库")
    reason: Optional[str] = None


class InventoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    goods_id: int
    store_id: int
    quantity: int
    safety_stock: int
    updated_at: Optional[datetime] = None
    # 列表展示用的名称，不是表字段
    goods_code: Optional[str] = None
    goods_name: Optional[str] = None
    store_name: Optional[str] = None


class InventoryFlow(Base):
    """库存变动流水：每次入库/出库都追加一条，只追加不修改。"""

    __tablename__ = "inventory_flow"
    __table_args__ = (
        Index("idx_inventory_flow_goods_id", "goods_id"),
        Index("idx_inventory_flow_store_id", "store_id"),
        Index("idx_inventory_flow_operator_id", "operator_id"),
        Index("idx_inventory_flow_created_at", "created_at"),
        {"comment": "库存变动流水表"},
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True, comment="主键")
    goods_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("goods.id", name="fk_inventory_flow_goods_id"), nullable=False, comment="商品"
    )
    store_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("store.id", name="fk_inventory_flow_store_id"), nullable=False, comment="门店"
    )
    change: Mapped[int] = mapped_column(Integer, nullable=False, comment="变动数量：正数入库，负数出库")
    before_quantity: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"), comment="变动前库存")
    after_quantity: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"), comment="变动后库存")
    reason: Mapped[Optional[str]] = mapped_column(String(255), default=None, comment="变动原因")
    operator_id: Mapped[Optional[int]] = mapped_column(
        BigInteger, ForeignKey("sys_user.id", name="fk_inventory_flow_operator_id"), default=None, comment="操作人"
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())


class InventoryFlowOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    goods_id: int
    store_id: int
    change: int
    before_quantity: int
    after_quantity: int
    reason: Optional[str] = None
    operator_id: Optional[int] = None
    created_at: Optional[datetime] = None
    # 查询时补充的显示名称
    goods_code: Optional[str] = None
    goods_name: Optional[str] = None
    store_name: Optional[str] = None
    operator_name: Optional[str] = None
