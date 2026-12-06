"""售后工单 + 工单流转记录。"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict
from sqlalchemy import BigInteger, DateTime, ForeignKey, Index, SmallInteger, String, Text, UniqueConstraint, func, text
from sqlalchemy.orm import Mapped, mapped_column

from core.database import Base


class WorkOrder(Base):
    """售后工单表。"""

    __tablename__ = "work_order"
    __table_args__ = (
        UniqueConstraint("work_no", name="uk_work_order_work_no"),
        Index("idx_work_order_order_id", "order_id"),
        Index("idx_work_order_store_id", "store_id"),
        Index("idx_work_order_customer_id", "customer_id"),
        Index("idx_work_order_goods_id", "goods_id"),
        Index("idx_work_order_status", "status"),
        Index("idx_work_order_assignee_id", "assignee_id"),
        {"comment": "售后工单表"},
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True, comment="主键")
    work_no: Mapped[str] = mapped_column(String(32), nullable=False, comment="工单编号")
    order_id: Mapped[Optional[int]] = mapped_column(
        BigInteger, ForeignKey("orders.id", name="fk_work_order_order_id"), default=None, comment="关联订单"
    )
    store_id: Mapped[Optional[int]] = mapped_column(
        BigInteger, ForeignKey("store.id", name="fk_work_order_store_id"), default=None, comment="门店"
    )
    customer_id: Mapped[Optional[int]] = mapped_column(
        BigInteger, ForeignKey("customer.id", name="fk_work_order_customer_id"), default=None, comment="客户"
    )
    goods_id: Mapped[Optional[int]] = mapped_column(
        BigInteger, ForeignKey("goods.id", name="fk_work_order_goods_id"), default=None, comment="关联商品"
    )
    work_type: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default="other", comment="return 退货 / exchange 换货 / repair 维修 / complaint 投诉 / other"
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False, comment="工单标题")
    content: Mapped[Optional[str]] = mapped_column(Text, default=None, comment="问题描述")
    priority: Mapped[str] = mapped_column(
        String(16), nullable=False, server_default="normal", comment="low / normal / high / urgent"
    )
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default="pending", comment="pending / processing / resolved / closed / cancelled"
    )
    creator_id: Mapped[Optional[int]] = mapped_column(
        BigInteger, ForeignKey("sys_user.id", name="fk_work_order_creator_id"), default=None, comment="创建人"
    )
    assignee_id: Mapped[Optional[int]] = mapped_column(
        BigInteger, ForeignKey("sys_user.id", name="fk_work_order_assignee_id"), default=None, comment="处理人"
    )
    expect_at: Mapped[Optional[datetime]] = mapped_column(DateTime, default=None, comment="期望完成时间")
    finished_at: Mapped[Optional[datetime]] = mapped_column(DateTime, default=None, comment="实际完成时间")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )
    deleted: Mapped[int] = mapped_column(SmallInteger, nullable=False, server_default=text("0"), comment="软删除标记")


class WorkOrderFlow(Base):
    """工单流转记录表（纯流水，只追加不修改，所以不加 deleted）。"""

    __tablename__ = "work_order_flow"
    __table_args__ = (
        Index("idx_work_order_flow_work_order_id", "work_order_id"),
        Index("idx_work_order_flow_operator_id", "operator_id"),
        {"comment": "工单流转记录表"},
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True, comment="主键")
    work_order_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("work_order.id", name="fk_work_order_flow_work_order_id", ondelete="CASCADE"),
        nullable=False,
        comment="工单",
    )
    action: Mapped[str] = mapped_column(String(32), nullable=False, comment="create 创建 / assign 派单 / process 处理 / resolve 解决 / close 关闭")
    from_status: Mapped[Optional[str]] = mapped_column(String(32), default=None, comment="变更前状态")
    to_status: Mapped[Optional[str]] = mapped_column(String(32), default=None, comment="变更后状态")
    operator_id: Mapped[Optional[int]] = mapped_column(
        BigInteger, ForeignKey("sys_user.id", name="fk_work_order_flow_operator_id"), default=None, comment="操作人"
    )
    remark: Mapped[Optional[str]] = mapped_column(String(500), default=None, comment="处理说明")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())


class WorkOrderComment(Base):
    """工单内部留言：客服/售后同事之间的沟通记录，可带一个附件。"""

    __tablename__ = "work_order_comment"
    __table_args__ = (
        Index("idx_work_order_comment_work_order_id", "work_order_id"),
        Index("idx_work_order_comment_user_id", "user_id"),
        {"comment": "工单内部留言表"},
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True, comment="主键")
    work_order_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("work_order.id", name="fk_work_order_comment_work_order_id", ondelete="CASCADE"),
        nullable=False,
        comment="工单",
    )
    user_id: Mapped[Optional[int]] = mapped_column(
        BigInteger, ForeignKey("sys_user.id", name="fk_work_order_comment_user_id"), default=None, comment="留言人"
    )
    content: Mapped[str] = mapped_column(Text, nullable=False, comment="留言内容")
    attachment_name: Mapped[Optional[str]] = mapped_column(String(255), default=None, comment="附件原始文件名")
    attachment_path: Mapped[Optional[str]] = mapped_column(String(500), default=None, comment="附件存储路径")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    deleted: Mapped[int] = mapped_column(SmallInteger, nullable=False, server_default=text("0"), comment="软删除标记")


# ---------------- schema ----------------


class WorkOrderCreate(BaseModel):
    title: str
    content: Optional[str] = None
    work_type: str = "other"
    priority: str = "normal"
    order_id: Optional[int] = None
    store_id: Optional[int] = None
    customer_id: Optional[int] = None
    goods_id: Optional[int] = None
    assignee_id: Optional[int] = None
    expect_at: Optional[datetime] = None


class WorkOrderStatusUpdate(BaseModel):
    status: str
    remark: Optional[str] = None


class WorkOrderAssign(BaseModel):
    assignee_id: int
    remark: Optional[str] = None


class WorkOrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    work_no: str
    order_id: Optional[int] = None
    store_id: Optional[int] = None
    customer_id: Optional[int] = None
    goods_id: Optional[int] = None
    work_type: str
    title: str
    content: Optional[str] = None
    priority: str
    status: str
    creator_id: Optional[int] = None
    assignee_id: Optional[int] = None
    expect_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    # 下面几个是查询时补充的显示名称，不是表字段
    customer_name: Optional[str] = None
    goods_name: Optional[str] = None
    store_name: Optional[str] = None
    creator_name: Optional[str] = None
    assignee_name: Optional[str] = None


class WorkOrderFlowOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    work_order_id: int
    action: str
    from_status: Optional[str] = None
    to_status: Optional[str] = None
    operator_id: Optional[int] = None
    operator_name: Optional[str] = None
    remark: Optional[str] = None
    created_at: Optional[datetime] = None


class WorkOrderCommentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    work_order_id: int
    user_id: Optional[int] = None
    content: str
    attachment_name: Optional[str] = None
    has_attachment: bool = False
    created_at: Optional[datetime] = None
    # 查询时补充的显示名称
    user_name: Optional[str] = None
    user_department: Optional[str] = None
