"""工单业务服务：列表、详情、创建、状态流转、指派、流转日志、表单选项。"""

import random
from datetime import datetime

from fastapi import HTTPException
from sqlalchemy import or_
from sqlalchemy.orm import Session

from models.customer import Customer
from models.goods import Goods
from models.rbac import SysUser
from models.store import Store
from models.workorder import (
    WorkOrder,
    WorkOrderComment,
    WorkOrderCommentOut,
    WorkOrderCreate,
    WorkOrderFlow,
    WorkOrderFlowOut,
    WorkOrderOut,
)
from utils.common import page_result

# 允许的状态流转：只能按售后流程往下走，不能从已关闭/已取消跳回来
STATUS_FLOW = {
    "pending": {"processing", "cancelled"},
    "processing": {"resolved", "cancelled"},
    "resolved": {"closed"},
    "closed": set(),
    "cancelled": set(),
}

# 目标状态对应的流转动作
ACTION_MAP = {
    "processing": "process",
    "resolved": "resolve",
    "closed": "close",
    "cancelled": "cancel",
}

ACTION_TEXT = {
    "create": "创建工单",
    "assign": "指派工单",
    "process": "开始处理",
    "resolve": "处理完成",
    "close": "关闭工单",
    "cancel": "取消工单",
}


def _gen_work_no() -> str:
    """工单号：WO + 时间 + 4 位随机数，避免同一秒内重复。"""
    return f"WO{datetime.now().strftime('%Y%m%d%H%M%S')}{random.randint(1000, 9999)}"


def _get_order_or_404(db: Session, order_id: int) -> WorkOrder:
    order = db.get(WorkOrder, order_id)
    if order is None or order.deleted == 1:
        raise HTTPException(status_code=404, detail="工单不存在")
    return order


def _name_maps(db: Session, orders: list[WorkOrder]):
    """一次性把客户/商品/门店/用户的名称查出来，避免循环里逐条查库。"""
    customer_ids = {order.customer_id for order in orders if order.customer_id}
    goods_ids = {order.goods_id for order in orders if order.goods_id}
    store_ids = {order.store_id for order in orders if order.store_id}
    user_ids = set()
    for order in orders:
        if order.creator_id:
            user_ids.add(order.creator_id)
        if order.assignee_id:
            user_ids.add(order.assignee_id)

    customers = (
        dict(db.query(Customer.id, Customer.name).filter(Customer.id.in_(customer_ids)).all())
        if customer_ids
        else {}
    )
    goods = (
        dict(db.query(Goods.id, Goods.name).filter(Goods.id.in_(goods_ids)).all()) if goods_ids else {}
    )
    stores = (
        dict(db.query(Store.id, Store.store_name).filter(Store.id.in_(store_ids)).all())
        if store_ids
        else {}
    )
    users = (
        dict(db.query(SysUser.id, SysUser.real_name).filter(SysUser.id.in_(user_ids)).all())
        if user_ids
        else {}
    )
    return customers, goods, stores, users


def _to_out(order: WorkOrder, customers, goods, stores, users) -> WorkOrderOut:
    out = WorkOrderOut.model_validate(order)
    out.customer_name = customers.get(order.customer_id)
    out.goods_name = goods.get(order.goods_id)
    out.store_name = stores.get(order.store_id)
    out.creator_name = users.get(order.creator_id)
    out.assignee_name = users.get(order.assignee_id)
    return out


def list_orders(
    db: Session,
    page: int = 1,
    size: int = 10,
    status: str | None = None,
    work_type: str | None = None,
    priority: str | None = None,
    store_id: int | None = None,
    customer_id: int | None = None,
    assignee_id: int | None = None,
    keyword: str | None = None,
    mine: bool = False,
    overdue: bool = False,
    urgent: bool = False,
    current_user_id: int | None = None,
):
    query = db.query(WorkOrder).filter(WorkOrder.deleted == 0)
    if status:
        query = query.filter(WorkOrder.status == status)
    if work_type:
        query = query.filter(WorkOrder.work_type == work_type)
    if priority:
        query = query.filter(WorkOrder.priority == priority)
    if store_id:
        query = query.filter(WorkOrder.store_id == store_id)
    if customer_id:
        query = query.filter(WorkOrder.customer_id == customer_id)
    if assignee_id:
        query = query.filter(WorkOrder.assignee_id == assignee_id)
    # 快捷筛选：我的待办 / 紧急 / 超时
    if mine and current_user_id:
        query = query.filter(
            WorkOrder.assignee_id == current_user_id,
            WorkOrder.status.in_(("pending", "processing")),
        )
    if urgent:
        query = query.filter(WorkOrder.priority == "urgent")
    if overdue:
        query = query.filter(
            WorkOrder.expect_at.isnot(None),
            WorkOrder.expect_at < datetime.now(),
            WorkOrder.status.in_(("pending", "processing")),
        )
    if keyword:
        like = f"%{keyword}%"
        query = query.filter(or_(WorkOrder.work_no.like(like), WorkOrder.title.like(like)))

    query = query.order_by(WorkOrder.id.desc())
    total = query.count()
    rows = query.offset((page - 1) * size).limit(size).all()
    maps = _name_maps(db, rows)
    items = [_to_out(row, *maps) for row in rows]
    return page_result(items, total, page, size)


def get_order(db: Session, order_id: int):
    order = _get_order_or_404(db, order_id)
    maps = _name_maps(db, [order])
    return _to_out(order, *maps)


def _check_user(db: Session, user_id: int, label: str):
    user = db.query(SysUser).filter(SysUser.id == user_id, SysUser.deleted == 0).first()
    if user is None:
        raise HTTPException(status_code=400, detail=f"{label}不存在")
    if user.status != 1:
        raise HTTPException(status_code=400, detail=f"{label}已被禁用")
    return user


def create_order(db: Session, payload: WorkOrderCreate, creator_id: int):
    customer = None
    if payload.customer_id:
        customer = db.query(Customer).filter(Customer.id == payload.customer_id, Customer.deleted == 0).first()
        if customer is None:
            raise HTTPException(status_code=400, detail="客户不存在")
    if payload.goods_id:
        if db.query(Goods).filter(Goods.id == payload.goods_id, Goods.deleted == 0).first() is None:
            raise HTTPException(status_code=400, detail="商品不存在")
    if payload.store_id:
        if db.query(Store).filter(Store.id == payload.store_id, Store.deleted == 0).first() is None:
            raise HTTPException(status_code=400, detail="门店不存在")
    assignee = _check_user(db, payload.assignee_id, "处理人") if payload.assignee_id else None

    # 没选门店时，默认用客户归属门店
    store_id = payload.store_id or (customer.store_id if customer else None)

    order = WorkOrder(
        work_no=_gen_work_no(),
        order_id=payload.order_id,
        store_id=store_id,
        customer_id=payload.customer_id,
        goods_id=payload.goods_id,
        work_type=payload.work_type,
        title=payload.title,
        content=payload.content,
        priority=payload.priority,
        status="pending",
        creator_id=creator_id,
        assignee_id=assignee.id if assignee else None,
        expect_at=payload.expect_at,
    )
    db.add(order)
    db.flush()

    remark = "创建工单"
    if assignee:
        remark += f"，指派给 {assignee.real_name or assignee.username}"
    db.add(
        WorkOrderFlow(
            work_order_id=order.id,
            action="create",
            from_status=None,
            to_status="pending",
            operator_id=creator_id,
            remark=remark,
        )
    )
    db.commit()
    db.refresh(order)
    maps = _name_maps(db, [order])
    return _to_out(order, *maps)


def update_status(
    db: Session,
    order_id: int,
    status: str,
    remark: str | None,
    operator: SysUser,
):
    order = _get_order_or_404(db, order_id)
    allowed = STATUS_FLOW.get(order.status, set())
    if status not in allowed:
        raise HTTPException(
            status_code=400,
            detail=f"当前状态（{order.status}）不允许变更为 {status}",
        )

    from_status = order.status
    order.status = status
    if status in ("resolved", "closed"):
        order.finished_at = datetime.now()
        if order.assignee_id is None:
            order.assignee_id = operator.id
    if status == "processing" and order.assignee_id is None:
        order.assignee_id = operator.id

    db.add(
        WorkOrderFlow(
            work_order_id=order.id,
            action=ACTION_MAP.get(status, "process"),
            from_status=from_status,
            to_status=status,
            operator_id=operator.id,
            remark=remark or ACTION_TEXT.get(ACTION_MAP.get(status, ""), status),
        )
    )
    db.commit()
    db.refresh(order)
    maps = _name_maps(db, [order])
    return _to_out(order, *maps)


def assign_order(db: Session, order_id: int, assignee_id: int, remark: str | None, operator: SysUser):
    order = _get_order_or_404(db, order_id)
    if order.status in ("closed", "cancelled"):
        raise HTTPException(status_code=400, detail="已关闭或已取消的工单不能指派")
    assignee = _check_user(db, assignee_id, "处理人")

    from_status = order.status
    order.assignee_id = assignee.id
    # 指派后如果还没开始处理，自动进入处理中
    if order.status == "pending":
        order.status = "processing"

    db.add(
        WorkOrderFlow(
            work_order_id=order.id,
            action="assign",
            from_status=from_status,
            to_status=order.status,
            operator_id=operator.id,
            remark=remark or f"指派给 {assignee.real_name or assignee.username}",
        )
    )
    db.commit()
    db.refresh(order)
    maps = _name_maps(db, [order])
    return _to_out(order, *maps)


def list_flows(db: Session, order_id: int):
    _get_order_or_404(db, order_id)
    rows = (
        db.query(WorkOrderFlow)
        .filter(WorkOrderFlow.work_order_id == order_id)
        .order_by(WorkOrderFlow.id)
        .all()
    )
    operator_ids = {row.operator_id for row in rows if row.operator_id}
    users = (
        dict(db.query(SysUser.id, SysUser.real_name).filter(SysUser.id.in_(operator_ids)).all())
        if operator_ids
        else {}
    )
    items = []
    for row in rows:
        out = WorkOrderFlowOut.model_validate(row)
        out.operator_name = users.get(row.operator_id)
        items.append(out)
    return items


def get_options(db: Session):
    """新建工单弹窗要用的下拉数据：客户、商品、门店、处理人。"""
    customers = (
        db.query(Customer)
        .filter(Customer.deleted == 0, Customer.status == 1)
        .order_by(Customer.id)
        .limit(200)
        .all()
    )
    goods = db.query(Goods).filter(Goods.deleted == 0, Goods.status == 1).order_by(Goods.id).limit(200).all()
    stores = db.query(Store).filter(Store.deleted == 0, Store.status == 1).order_by(Store.id).all()
    users = (
        db.query(SysUser)
        .filter(SysUser.deleted == 0, SysUser.status == 1)
        .order_by(SysUser.id)
        .limit(200)
        .all()
    )
    return {
        "customers": [
            {"id": item.id, "name": item.name, "phone": item.phone, "customer_no": item.customer_no, "store_id": item.store_id}
            for item in customers
        ],
        "goods": [{"id": item.id, "name": item.name, "goods_code": item.goods_code} for item in goods],
        "stores": [{"id": item.id, "name": item.store_name} for item in stores],
        "users": [{"id": item.id, "name": item.real_name or item.username, "username": item.username} for item in users],
    }


# ---------------- 内部留言 ----------------


def list_comments(db: Session, order_id: int):
    _get_order_or_404(db, order_id)
    rows = (
        db.query(WorkOrderComment)
        .filter(WorkOrderComment.work_order_id == order_id, WorkOrderComment.deleted == 0)
        .order_by(WorkOrderComment.id)
        .all()
    )
    user_ids = {row.user_id for row in rows if row.user_id}
    users = (
        {
            row[0]: (row[1], row[2])
            for row in db.query(SysUser.id, SysUser.real_name, SysUser.department)
            .filter(SysUser.id.in_(user_ids))
            .all()
        }
        if user_ids
        else {}
    )
    items = []
    for row in rows:
        out = WorkOrderCommentOut.model_validate(row)
        name, department = users.get(row.user_id, (None, None))
        out.user_name = name
        out.user_department = department
        out.has_attachment = bool(row.attachment_path)
        items.append(out)
    return items


def create_comment(
    db: Session,
    order_id: int,
    user_id: int,
    content: str,
    attachment_name: str | None = None,
    attachment_path: str | None = None,
):
    _get_order_or_404(db, order_id)
    if not content.strip() and not attachment_path:
        raise HTTPException(status_code=400, detail="留言内容不能为空")
    row = WorkOrderComment(
        work_order_id=order_id,
        user_id=user_id,
        content=content.strip() or "（附件）",
        attachment_name=attachment_name,
        attachment_path=attachment_path,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return list_comments(db, order_id)[-1] if row else None


def get_comment_attachment(db: Session, comment_id: int):
    row = db.get(WorkOrderComment, comment_id)
    if row is None or row.deleted == 1 or not row.attachment_path:
        raise HTTPException(status_code=404, detail="附件不存在")
    return row
