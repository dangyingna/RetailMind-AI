"""商品表。"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict
from sqlalchemy import BigInteger, DateTime, Index, Numeric, SmallInteger, String, UniqueConstraint, func, text
from sqlalchemy.orm import Mapped, mapped_column

from core.database import Base


class Goods(Base):
    """商品主数据表。"""

    __tablename__ = "goods"
    __table_args__ = (
        UniqueConstraint("goods_code", name="uk_goods_goods_code"),
        Index("idx_goods_category", "category"),
        Index("idx_goods_status", "status"),
        {"comment": "商品表"},
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True, comment="主键")
    goods_code: Mapped[str] = mapped_column(String(64), nullable=False, comment="商品编码（SKU）")
    name: Mapped[str] = mapped_column(String(200), nullable=False, comment="商品名称")
    category: Mapped[Optional[str]] = mapped_column(String(64), default=None, comment="商品分类")
    brand: Mapped[Optional[str]] = mapped_column(String(64), default=None, comment="品牌")
    spec: Mapped[Optional[str]] = mapped_column(String(64), default=None, comment="规格，如 250ml*12")
    unit: Mapped[str] = mapped_column(String(16), nullable=False, server_default="件", comment="单位")
    purchase_price: Mapped[float] = mapped_column(
        Numeric(12, 2), nullable=False, server_default=text("0.00"), comment="进货价"
    )
    sale_price: Mapped[float] = mapped_column(
        Numeric(12, 2), nullable=False, server_default=text("0.00"), comment="销售价"
    )
    status: Mapped[int] = mapped_column(SmallInteger, nullable=False, server_default=text("1"), comment="1 在售 / 0 下架")
    image_url: Mapped[Optional[str]] = mapped_column(String(500), default=None, comment="商品预览图地址")
    remark: Mapped[Optional[str]] = mapped_column(String(255), default=None, comment="备注")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )
    deleted: Mapped[int] = mapped_column(SmallInteger, nullable=False, server_default=text("0"), comment="软删除标记")


class GoodsCreate(BaseModel):
    goods_code: str
    name: str
    category: Optional[str] = None
    brand: Optional[str] = None
    spec: Optional[str] = None
    unit: str = "件"
    purchase_price: float = 0
    sale_price: float = 0
    status: int = 1
    image_url: Optional[str] = None
    remark: Optional[str] = None


class GoodsUpdate(BaseModel):
    """编辑商品：字段都可选，只改传了的。"""

    goods_code: Optional[str] = None
    name: Optional[str] = None
    category: Optional[str] = None
    brand: Optional[str] = None
    spec: Optional[str] = None
    unit: Optional[str] = None
    purchase_price: Optional[float] = None
    sale_price: Optional[float] = None
    status: Optional[int] = None
    image_url: Optional[str] = None
    remark: Optional[str] = None


class GoodsOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    goods_code: str
    name: str
    category: Optional[str] = None
    brand: Optional[str] = None
    spec: Optional[str] = None
    unit: str
    purchase_price: Optional[float] = None
    sale_price: Optional[float] = None
    status: int
    image_url: Optional[str] = None
    remark: Optional[str] = None
    created_at: Optional[datetime] = None
