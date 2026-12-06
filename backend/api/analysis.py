"""经营分析接口：工作台汇总看板 + NL2SQL 自然语言查数。"""

import time
import uuid
from datetime import date, datetime, time as dt_time, timedelta

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from core.database import get_db
from core.deps import require_permission
from models.ai_log import AiCallLog
from models.chat import ChatHistory
from models.customer import Customer
from models.goods import Goods
from models.inventory import Inventory
from models.knowledge import KnowledgeDocument
from models.order import Order, OrderItem
from models.rbac import SysUser
from models.store import Store
from models.workorder import WorkOrder
from services import nl2sql_service
from services.llm import LLMNotConfiguredError, get_llm_client

router = APIRouter(prefix="/analysis", tags=["经营分析"])

PAID_STATUSES = ("paid", "shipped", "completed")


class NL2SQLRequest(BaseModel):
    question: str = Field(min_length=2, max_length=500)


@router.get("/dashboard/summary", summary="工作台汇总（商品/工单/库存/知识库/AI 用量）")
def dashboard_summary(
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(require_permission("dashboard:view")),
):
    today_start = datetime.combine(date.today(), dt_time.min)
    month_start = datetime.combine(date.today().replace(day=1), dt_time.min)

    def count(model, *conditions):
        query = db.query(func.count(model.id)).filter(model.deleted == 0, *conditions)
        return int(query.scalar() or 0)

    workorder_status_rows = (
        db.query(WorkOrder.status, func.count(WorkOrder.id))
        .filter(WorkOrder.deleted == 0)
        .group_by(WorkOrder.status)
        .all()
    )
    workorder_by_status = {status: int(total) for status, total in workorder_status_rows}

    sales_amount = (
        db.query(func.coalesce(func.sum(Order.pay_amount), 0))
        .filter(Order.deleted == 0, Order.status.in_(PAID_STATUSES))
        .scalar()
        or 0
    )
    month_sales = (
        db.query(func.coalesce(func.sum(Order.pay_amount), 0))
        .filter(Order.deleted == 0, Order.status.in_(PAID_STATUSES), Order.created_at >= month_start)
        .scalar()
        or 0
    )

    # 低库存 Top5：库存与安全库存的差额越小越紧急
    low_stock_rows = (
        db.query(Inventory, Goods, Store)
        .join(Goods, Goods.id == Inventory.goods_id)
        .join(Store, Store.id == Inventory.store_id)
        .filter(
            Inventory.deleted == 0,
            Goods.deleted == 0,
            Store.deleted == 0,
            Inventory.quantity < Inventory.safety_stock,
        )
        .order_by((Inventory.quantity - Inventory.safety_stock).asc())
        .limit(5)
        .all()
    )
    recent_workorders = (
        db.query(WorkOrder)
        .filter(WorkOrder.deleted == 0)
        .order_by(WorkOrder.id.desc())
        .limit(5)
        .all()
    )

    ai_tokens_total = (
        db.query(func.coalesce(func.sum(AiCallLog.total_tokens), 0)).filter(AiCallLog.deleted == 0).scalar()
        or 0
    )

    # 近 7 天工单趋势：按创建日期聚合，缺失的日期补 0
    week_start_date = date.today() - timedelta(days=6)
    week_rows = (
        db.query(func.date(WorkOrder.created_at), func.count(WorkOrder.id))
        .filter(WorkOrder.deleted == 0, WorkOrder.created_at >= datetime.combine(week_start_date, dt_time.min))
        .group_by(func.date(WorkOrder.created_at))
        .all()
    )
    week_map = {str(day): int(total) for day, total in week_rows}
    workorder_trend_7d = [
        {
            "date": (week_start_date + timedelta(days=index)).strftime("%m-%d"),
            "full_date": (week_start_date + timedelta(days=index)).isoformat(),
            "count": week_map.get((week_start_date + timedelta(days=index)).isoformat(), 0),
        }
        for index in range(7)
    ]

    # 门店库存预警分布
    store_low_rows = (
        db.query(
            Inventory.store_id,
            func.count(Inventory.id),
            func.coalesce(func.sum(Inventory.quantity), 0),
        )
        .filter(Inventory.deleted == 0, Inventory.quantity < Inventory.safety_stock)
        .group_by(Inventory.store_id)
        .all()
    )
    store_names = dict(db.query(Store.id, Store.store_name).filter(Store.deleted == 0).all())
    store_low_stock = [
        {
            "store_id": store_id,
            "store_name": store_names.get(store_id, f"门店 {store_id}"),
            "low_count": int(low_count or 0),
            "quantity": int(quantity or 0),
        }
        for store_id, low_count, quantity in store_low_rows
    ]
    store_low_stock.sort(key=lambda item: item["low_count"], reverse=True)

    # 工作台展示最近 5 条自己的问答
    recent_chats = (
        db.query(ChatHistory)
        .filter(ChatHistory.user_id == current_user.id, ChatHistory.deleted == 0)
        .order_by(ChatHistory.id.desc())
        .limit(5)
        .all()
    )

    return {
        # 兼容工作台原有字段
        "store_count": count(Store),
        "goods_count": count(Goods),
        "customer_count": count(Customer),
        "order_count": count(Order),
        "workorder_open": workorder_by_status.get("pending", 0) + workorder_by_status.get("processing", 0),
        "inventory_records": count(Inventory),
        "ai_total_tokens": int(ai_tokens_total),
        # 看板扩展字段
        "goods_on_sale": count(Goods, Goods.status == 1),
        "sales_amount": float(sales_amount),
        "month_sales": float(month_sales),
        "workorder_total": int(sum(workorder_by_status.values())),
        "workorder_by_status": workorder_by_status,
        "workorder_pending": workorder_by_status.get("pending", 0),
        "workorder_today": count(WorkOrder, WorkOrder.created_at >= today_start),
        "kb_document_count": count(KnowledgeDocument),
        "kb_chunk_count": int(
            db.query(func.coalesce(func.sum(KnowledgeDocument.chunk_count), 0))
            .filter(KnowledgeDocument.deleted == 0)
            .scalar()
            or 0
        ),
        "inventory_total_quantity": int(
            db.query(func.coalesce(func.sum(Inventory.quantity), 0))
            .filter(Inventory.deleted == 0)
            .scalar()
            or 0
        ),
        "inventory_below_safety": count(Inventory, Inventory.quantity < Inventory.safety_stock),
        "ai_calls_today": count(AiCallLog, AiCallLog.created_at >= today_start),
        "workorder_trend_7d": workorder_trend_7d,
        "store_low_stock": store_low_stock,
        "low_stock_items": [
            {
                "inventory_id": inventory.id,
                "goods_name": goods.name,
                "goods_code": goods.goods_code,
                "store_name": store.store_name,
                "quantity": inventory.quantity,
                "safety_stock": inventory.safety_stock,
            }
            for inventory, goods, store in low_stock_rows
        ],
        "recent_workorders": [
            {
                "id": order.id,
                "work_no": order.work_no,
                "title": order.title,
                "work_type": order.work_type,
                "priority": order.priority,
                "status": order.status,
                "created_at": order.created_at,
            }
            for order in recent_workorders
        ],
        "recent_chats": [
            {
                "id": row.id,
                "session_id": row.session_id,
                "question": row.question,
                "answer": (row.answer or "")[:120],
                "created_at": row.created_at,
            }
            for row in recent_chats
        ],
    }


@router.get("/charts", summary="经营分析图表：商品销量排行 / 门店库存周转 / 售后工单统计")
def analysis_charts(
    db: Session = Depends(get_db),
    _perm: SysUser = Depends(require_permission("analysis:view")),
):
    since_90 = datetime.combine(date.today() - timedelta(days=89), dt_time.min)
    since_30 = datetime.combine(date.today() - timedelta(days=29), dt_time.min)

    # 1. 商品销量排行（近 90 天已支付订单）
    goods_rows = (
        db.query(
            OrderItem.goods_name,
            func.sum(OrderItem.quantity),
            func.sum(OrderItem.amount),
        )
        .join(Order, Order.id == OrderItem.order_id)
        .filter(
            Order.deleted == 0,
            OrderItem.deleted == 0,
            Order.status.in_(PAID_STATUSES),
            Order.created_at >= since_90,
        )
        .group_by(OrderItem.goods_name)
        .order_by(func.sum(OrderItem.amount).desc())
        .limit(8)
        .all()
    )
    goods_ranking = [
        {"name": name, "quantity": int(quantity or 0), "amount": float(amount or 0)}
        for name, quantity, amount in goods_rows
    ]

    # 2. 门店库存周转：近 30 天销量 / 当前库存总量
    inventory_rows = (
        db.query(Inventory.store_id, func.coalesce(func.sum(Inventory.quantity), 0))
        .filter(Inventory.deleted == 0)
        .group_by(Inventory.store_id)
        .all()
    )
    inventory_map = {store_id: int(total or 0) for store_id, total in inventory_rows}
    sales_rows = (
        db.query(Order.store_id, func.coalesce(func.sum(OrderItem.quantity), 0))
        .join(OrderItem, OrderItem.order_id == Order.id)
        .filter(
            Order.deleted == 0,
            OrderItem.deleted == 0,
            Order.status.in_(PAID_STATUSES),
            Order.created_at >= since_30,
            Order.store_id.isnot(None),
        )
        .group_by(Order.store_id)
        .all()
    )
    sales_map = {store_id: int(quantity or 0) for store_id, quantity in sales_rows}
    store_names = dict(db.query(Store.id, Store.store_name).filter(Store.deleted == 0).all())
    turnover = []
    for store_id, store_name in store_names.items():
        stock = inventory_map.get(store_id, 0)
        sold = sales_map.get(store_id, 0)
        turnover.append(
            {
                "store_id": store_id,
                "store_name": store_name,
                "sold_30d": sold,
                "stock": stock,
                "turnover": round(sold / stock, 2) if stock else 0,
            }
        )
    turnover.sort(key=lambda item: item["sold_30d"], reverse=True)

    # 3. 售后工单统计：按类型、按状态
    type_rows = (
        db.query(WorkOrder.work_type, func.count(WorkOrder.id))
        .filter(WorkOrder.deleted == 0)
        .group_by(WorkOrder.work_type)
        .all()
    )
    status_rows = (
        db.query(WorkOrder.status, func.count(WorkOrder.id))
        .filter(WorkOrder.deleted == 0)
        .group_by(WorkOrder.status)
        .all()
    )
    priority_rows = (
        db.query(WorkOrder.priority, func.count(WorkOrder.id))
        .filter(WorkOrder.deleted == 0)
        .group_by(WorkOrder.priority)
        .all()
    )
    return {
        "goods_ranking": goods_ranking,
        "store_turnover": turnover[:10],
        "workorder_by_type": {key: int(value) for key, value in type_rows},
        "workorder_by_status": {key: int(value) for key, value in status_rows},
        "workorder_by_priority": {key: int(value) for key, value in priority_rows},
    }


def _log_ai(
    db: Session,
    *,
    request_id: str,
    user_id: int,
    model_name: str,
    provider: str,
    latency_ms: int,
    usage: dict | None,
    success: int,
    error_msg: str | None = None,
):
    usage = usage or {}
    db.add(
        AiCallLog(
            request_id=request_id,
            user_id=user_id,
            scene="nl2sql",
            provider=provider,
            model_name=model_name,
            prompt_tokens=int(usage.get("prompt_tokens", 0) or 0),
            completion_tokens=int(usage.get("completion_tokens", 0) or 0),
            total_tokens=int(usage.get("total_tokens", 0) or 0),
            latency_ms=latency_ms,
            success=success,
            error_msg=(error_msg or "")[:500] or None,
        )
    )
    db.commit()


@router.post("/nl2sql", summary="自然语言查数：生成 SQL → 安全校验 → 执行 → 返回结果")
def nl2sql(
    payload: NL2SQLRequest,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(require_permission("analysis:nl2sql")),
):
    client = get_llm_client()
    if not client.configured:
        raise HTTPException(status_code=503, detail="未配置大模型 API Key，无法使用 NL2SQL")

    question = payload.question.strip()
    request_id = uuid.uuid4().hex
    started = time.perf_counter()

    try:
        result = client.chat(nl2sql_service.build_messages(question), temperature=0.1)
    except LLMNotConfiguredError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except Exception as exc:
        _log_ai(
            db,
            request_id=request_id,
            user_id=current_user.id,
            model_name="",
            provider="",
            latency_ms=int((time.perf_counter() - started) * 1000),
            usage=None,
            success=0,
            error_msg=f"模型调用失败：{exc}",
        )
        raise HTTPException(status_code=502, detail=f"模型调用失败：{exc}")

    latency_ms = int((time.perf_counter() - started) * 1000)
    sql, explanation = nl2sql_service.parse_model_output(result.content)

    try:
        safe_sql = nl2sql_service.validate_sql(sql)
    except HTTPException as exc:
        _log_ai(
            db,
            request_id=request_id,
            user_id=current_user.id,
            model_name=result.model,
            provider=result.provider,
            latency_ms=latency_ms,
            usage=result.usage,
            success=0,
            error_msg=f"SQL 校验失败：{exc.detail}；原始 SQL：{sql[:300]}",
        )
        raise HTTPException(status_code=400, detail=f"生成的 SQL 未通过安全校验：{exc.detail}")

    try:
        columns, rows = nl2sql_service.execute_sql(db, safe_sql)
    except SQLAlchemyError as exc:
        db.rollback()
        message = str(getattr(exc, "orig", exc))
        _log_ai(
            db,
            request_id=request_id,
            user_id=current_user.id,
            model_name=result.model,
            provider=result.provider,
            latency_ms=latency_ms,
            usage=result.usage,
            success=0,
            error_msg=f"SQL 执行失败：{message}；SQL：{safe_sql[:300]}",
        )
        raise HTTPException(status_code=400, detail=f"SQL 执行失败：{message}")

    _log_ai(
        db,
        request_id=request_id,
        user_id=current_user.id,
        model_name=result.model,
        provider=result.provider,
        latency_ms=latency_ms,
        usage=result.usage,
        success=1,
    )

    return {
        "question": question,
        "sql": safe_sql,
        "explanation": explanation,
        "columns": columns,
        "rows": rows,
        "row_count": len(rows),
        "model": result.model,
        "provider": result.provider,
        "usage": result.usage,
        "latency_ms": latency_ms,
        "request_id": request_id,
    }
