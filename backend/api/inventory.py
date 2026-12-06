"""库存接口：列表、新增、调整、变动流水、门店汇总、库存趋势、表单选项。"""

from datetime import date, datetime, time as dt_time, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import case, func, or_
from sqlalchemy.orm import Session

from core.database import get_db
from core.deps import require_permission
from models.goods import Goods
from models.inventory import (
    Inventory,
    InventoryAdjust,
    InventoryCreate,
    InventoryFlow,
    InventoryFlowOut,
    InventoryOut,
)
from models.rbac import SysUser
from models.store import Store
from utils.common import page_result

router = APIRouter(prefix="/inventory", tags=["库存"])


def _enrich(db: Session, records: list[Inventory]) -> list[InventoryOut]:
    """给库存记录补上商品编码、商品名、门店名，供列表展示。"""
    goods_ids = {record.goods_id for record in records}
    store_ids = {record.store_id for record in records}

    goods_map = {}
    if goods_ids:
        rows = db.query(Goods.id, Goods.goods_code, Goods.name).filter(Goods.id.in_(goods_ids)).all()
        goods_map = {row[0]: (row[1], row[2]) for row in rows}
    store_map = (
        dict(db.query(Store.id, Store.store_name).filter(Store.id.in_(store_ids)).all())
        if store_ids
        else {}
    )

    items = []
    for record in records:
        out = InventoryOut.model_validate(record)
        out.goods_code, out.goods_name = goods_map.get(record.goods_id, (None, None))
        out.store_name = store_map.get(record.store_id)
        items.append(out)
    return items


def _write_flow(
    db: Session,
    record: Inventory,
    change: int,
    before_quantity: int,
    reason: str | None,
    operator_id: int | None,
) -> None:
    """写一条库存变动流水，只 flush 不 commit，由调用方统一提交。"""
    db.add(
        InventoryFlow(
            goods_id=record.goods_id,
            store_id=record.store_id,
            change=change,
            before_quantity=before_quantity,
            after_quantity=record.quantity,
            reason=(reason or "")[:255] or None,
            operator_id=operator_id,
        )
    )


@router.get("", summary="库存列表（分页，支持商品名称/编码、门店筛选）")
def list_inventory(
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=100),
    store_id: int | None = None,
    goods_id: int | None = None,
    keyword: str | None = None,
    only_low: bool = False,
    db: Session = Depends(get_db),
    _perm: SysUser = Depends(require_permission("inventory:view")),
):
    query = db.query(Inventory).filter(Inventory.deleted == 0)
    if store_id:
        query = query.filter(Inventory.store_id == store_id)
    if goods_id:
        query = query.filter(Inventory.goods_id == goods_id)
    if only_low:
        query = query.filter(Inventory.quantity < Inventory.safety_stock)
    if keyword:
        like = f"%{keyword}%"
        query = query.join(Goods, Goods.id == Inventory.goods_id).filter(
            or_(Goods.name.like(like), Goods.goods_code.like(like))
        )
    query = query.order_by(Inventory.id.desc())
    total = query.count()
    records = query.offset((page - 1) * size).limit(size).all()
    return page_result(_enrich(db, records), total, page, size)


@router.get("/options", summary="新增库存下拉选项（商品/门店）")
def options(
    db: Session = Depends(get_db),
    _perm: SysUser = Depends(require_permission("inventory:view")),
):
    goods = (
        db.query(Goods)
        .filter(Goods.deleted == 0, Goods.status == 1)
        .order_by(Goods.id)
        .limit(200)
        .all()
    )
    stores = db.query(Store).filter(Store.deleted == 0, Store.status == 1).order_by(Store.id).all()
    return {
        "goods": [{"id": item.id, "name": item.name, "goods_code": item.goods_code} for item in goods],
        "stores": [{"id": item.id, "name": item.store_name} for item in stores],
    }


@router.get("/flows", summary="库存变动流水（分页，可按商品/门店/关键字筛选）")
def list_flows(
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=100),
    goods_id: int | None = None,
    store_id: int | None = None,
    keyword: str | None = None,
    db: Session = Depends(get_db),
    _perm: SysUser = Depends(require_permission("inventory:view")),
):
    query = db.query(InventoryFlow)
    if goods_id:
        query = query.filter(InventoryFlow.goods_id == goods_id)
    if store_id:
        query = query.filter(InventoryFlow.store_id == store_id)
    if keyword:
        like = f"%{keyword}%"
        query = query.join(Goods, Goods.id == InventoryFlow.goods_id).filter(
            or_(Goods.name.like(like), Goods.goods_code.like(like))
        )
    query = query.order_by(InventoryFlow.id.desc())
    total = query.count()
    rows = query.offset((page - 1) * size).limit(size).all()

    goods_ids = {row.goods_id for row in rows}
    store_ids = {row.store_id for row in rows}
    user_ids = {row.operator_id for row in rows if row.operator_id}
    goods_map = (
        {row[0]: (row[1], row[2]) for row in db.query(Goods.id, Goods.goods_code, Goods.name).filter(Goods.id.in_(goods_ids)).all()}
        if goods_ids
        else {}
    )
    store_map = (
        dict(db.query(Store.id, Store.store_name).filter(Store.id.in_(store_ids)).all()) if store_ids else {}
    )
    user_map = (
        dict(db.query(SysUser.id, SysUser.real_name).filter(SysUser.id.in_(user_ids)).all()) if user_ids else {}
    )

    items = []
    for row in rows:
        out = InventoryFlowOut.model_validate(row)
        out.goods_code, out.goods_name = goods_map.get(row.goods_id, (None, None))
        out.store_name = store_map.get(row.store_id)
        out.operator_name = user_map.get(row.operator_id)
        items.append(out)
    return page_result(items, total, page, size)


@router.get("/store-summary", summary="门店库存汇总（总量 / SKU 数 / 预警数）")
def store_summary(
    db: Session = Depends(get_db),
    _perm: SysUser = Depends(require_permission("inventory:view")),
):
    rows = (
        db.query(
            Inventory.store_id,
            func.coalesce(func.sum(Inventory.quantity), 0),
            func.count(Inventory.id),
            func.coalesce(
                func.sum(case((Inventory.quantity < Inventory.safety_stock, 1), else_=0)), 0
            ),
        )
        .filter(Inventory.deleted == 0)
        .group_by(Inventory.store_id)
        .all()
    )
    store_names = dict(db.query(Store.id, Store.store_name).filter(Store.deleted == 0).all())
    items = [
        {
            "store_id": store_id,
            "store_name": store_names.get(store_id, f"门店 {store_id}"),
            "total_quantity": int(total or 0),
            "sku_count": int(sku_count or 0),
            "low_count": int(low_count or 0),
        }
        for store_id, total, sku_count, low_count in rows
    ]
    items.sort(key=lambda item: item["total_quantity"], reverse=True)
    return {
        "stores": items,
        "store_count": len(items),
        "total_quantity": sum(item["total_quantity"] for item in items),
        "low_count": sum(item["low_count"] for item in items),
    }


@router.get("/trend", summary="库存趋势（按天汇总变动，用于折线图/迷你图）")
def inventory_trend(
    goods_id: int | None = None,
    store_id: int | None = None,
    days: int = Query(14, ge=1, le=90),
    db: Session = Depends(get_db),
    _perm: SysUser = Depends(require_permission("inventory:view")),
):
    today = date.today()
    start_date = today - timedelta(days=days - 1)
    start_at = datetime.combine(start_date, dt_time.min)

    flow_query = db.query(InventoryFlow).filter(InventoryFlow.created_at >= start_at)
    inventory_query = db.query(func.coalesce(func.sum(Inventory.quantity), 0)).filter(Inventory.deleted == 0)
    if goods_id:
        flow_query = flow_query.filter(InventoryFlow.goods_id == goods_id)
        inventory_query = inventory_query.filter(Inventory.goods_id == goods_id)
    if store_id:
        flow_query = flow_query.filter(InventoryFlow.store_id == store_id)
        inventory_query = inventory_query.filter(Inventory.store_id == store_id)

    current_total = int(inventory_query.scalar() or 0)
    flows = flow_query.order_by(InventoryFlow.created_at).all()

    daily_change = {start_date + timedelta(days=index): 0 for index in range(days)}
    for row in flows:
        day = row.created_at.date()
        if day in daily_change:
            daily_change[day] += int(row.change or 0)

    # 用「当前库存 - 期间总变动」倒推期初库存，再逐日累加，得到趋势曲线
    baseline = current_total - sum(daily_change.values())
    points = []
    running = baseline
    for day in sorted(daily_change):
        running += daily_change[day]
        points.append(
            {
                "date": day.strftime("%m-%d"),
                "full_date": day.isoformat(),
                "change": daily_change[day],
                "quantity": running,
            }
        )
    return {"points": points, "current_total": current_total, "total_change": sum(daily_change.values())}


@router.post("", response_model=InventoryOut, summary="新增库存记录（正数入库）")
def create_inventory(
    payload: InventoryCreate,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(require_permission("inventory:adjust")),
):
    goods = db.query(Goods).filter(Goods.id == payload.goods_id, Goods.deleted == 0).first()
    if goods is None:
        raise HTTPException(status_code=404, detail="商品不存在")
    if db.query(Store).filter(Store.id == payload.store_id, Store.deleted == 0).first() is None:
        raise HTTPException(status_code=404, detail="门店不存在")

    exists = (
        db.query(Inventory)
        .filter(
            Inventory.goods_id == payload.goods_id,
            Inventory.store_id == payload.store_id,
            Inventory.deleted == 0,
        )
        .first()
    )
    if exists:
        raise HTTPException(status_code=400, detail="该门店已有此商品的库存记录，请用调整接口")

    record = Inventory(**payload.model_dump())
    db.add(record)
    db.flush()
    if record.quantity:
        _write_flow(
            db,
            record,
            change=record.quantity,
            before_quantity=0,
            reason="新增库存记录",
            operator_id=current_user.id,
        )
    db.commit()
    db.refresh(record)
    return _enrich(db, [record])[0]


@router.post("/adjust", summary="库存增减（正数入库，负数出库）")
def adjust_inventory(
    payload: InventoryAdjust,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(require_permission("inventory:adjust")),
):
    if payload.change == 0:
        raise HTTPException(status_code=400, detail="调整数量不能为 0")

    record = (
        db.query(Inventory)
        .filter(
            Inventory.goods_id == payload.goods_id,
            Inventory.store_id == payload.store_id,
            Inventory.deleted == 0,
        )
        .first()
    )
    if record is None:
        goods = db.query(Goods).filter(Goods.id == payload.goods_id, Goods.deleted == 0).first()
        if goods is None:
            raise HTTPException(status_code=404, detail="商品不存在")
        if db.query(Store).filter(Store.id == payload.store_id, Store.deleted == 0).first() is None:
            raise HTTPException(status_code=404, detail="门店不存在")
        record = Inventory(goods_id=payload.goods_id, store_id=payload.store_id, quantity=0)
        db.add(record)
        db.flush()

    before_quantity = record.quantity or 0
    new_quantity = before_quantity + payload.change
    if new_quantity < 0:
        raise HTTPException(
            status_code=400,
            detail=f"库存不足：当前库存 {record.quantity}，本次出库 {abs(payload.change)}",
        )

    record.quantity = new_quantity
    _write_flow(
        db,
        record,
        change=payload.change,
        before_quantity=before_quantity,
        reason=payload.reason or ("采购入库" if payload.change > 0 else "销售出库"),
        operator_id=current_user.id,
    )
    db.commit()
    db.refresh(record)

    out = _enrich(db, [record])[0]
    return {
        "inventory_id": record.id,
        "goods_id": record.goods_id,
        "goods_name": out.goods_name,
        "store_id": record.store_id,
        "store_name": out.store_name,
        "quantity": record.quantity,
        "safety_stock": record.safety_stock,
        "below_safety_stock": record.quantity < record.safety_stock,
        "reason": payload.reason,
    }
