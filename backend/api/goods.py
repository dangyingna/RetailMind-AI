"""商品接口：列表、详情、新建、编辑、批量操作。"""

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import or_
from sqlalchemy.orm import Session

from core.database import get_db
from core.deps import require_permission
from models.goods import Goods, GoodsCreate, GoodsOut, GoodsUpdate
from models.rbac import SysUser
from utils.common import page_result

router = APIRouter(prefix="/goods", tags=["商品"])


class BatchStatusRequest(BaseModel):
    ids: list[int] = Field(min_length=1)
    status: int = Field(ge=0, le=1, description="1 上架 / 0 下架")


class BatchPriceRequest(BaseModel):
    ids: list[int] = Field(min_length=1)
    mode: str = Field(default="set", description="set 直接设为 / percent 按百分比调整")
    value: float = Field(description="set 时为售价；percent 时为涨跌幅，如 10 表示涨 10%")


class BatchCreateRequest(BaseModel):
    items: list[GoodsCreate] = Field(min_length=1)



def _get_goods_or_404(db: Session, goods_id: int) -> Goods:
    goods = db.get(Goods, goods_id)
    if goods is None or goods.deleted == 1:
        raise HTTPException(status_code=404, detail="商品不存在")
    return goods


def _check_price(purchase_price: float | None, sale_price: float | None) -> None:
    if purchase_price is not None and purchase_price < 0:
        raise HTTPException(status_code=400, detail="进货价不能为负数")
    if sale_price is not None and sale_price < 0:
        raise HTTPException(status_code=400, detail="销售价不能为负数")


@router.get("", summary="商品列表（分页，支持名称/编码检索）")
def list_goods(
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=100),
    keyword: str | None = None,
    category: str | None = None,
    status: int | None = None,
    db: Session = Depends(get_db),
    _perm: SysUser = Depends(require_permission("goods:view")),
):
    query = db.query(Goods).filter(Goods.deleted == 0)
    if keyword:
        like = f"%{keyword}%"
        query = query.filter(or_(Goods.name.like(like), Goods.goods_code.like(like)))
    if category:
        query = query.filter(Goods.category == category)
    if status is not None:
        query = query.filter(Goods.status == status)
    query = query.order_by(Goods.id.desc())
    total = query.count()
    items = query.offset((page - 1) * size).limit(size).all()
    return page_result([GoodsOut.model_validate(i) for i in items], total, page, size)


@router.post("", response_model=GoodsOut, summary="新建商品")
def create_goods(
    payload: GoodsCreate,
    db: Session = Depends(get_db),
    _perm: SysUser = Depends(require_permission("goods:create")),
):
    if db.query(Goods).filter(Goods.goods_code == payload.goods_code, Goods.deleted == 0).first():
        raise HTTPException(status_code=400, detail="该商品编码已存在")
    _check_price(payload.purchase_price, payload.sale_price)
    goods = Goods(**payload.model_dump())
    db.add(goods)
    db.commit()
    db.refresh(goods)
    return goods


@router.post("/batch-status", summary="批量上架/下架")
def batch_status(
    payload: BatchStatusRequest,
    db: Session = Depends(get_db),
    _perm: SysUser = Depends(require_permission("goods:create")),
):
    rows = db.query(Goods).filter(Goods.id.in_(payload.ids), Goods.deleted == 0).all()
    if not rows:
        raise HTTPException(status_code=404, detail="没有找到可操作的商品")
    for row in rows:
        row.status = payload.status
    db.commit()
    return {"updated": len(rows), "status": payload.status}


@router.post("/batch-price", summary="批量修改售价（直接设置或按百分比调整）")
def batch_price(
    payload: BatchPriceRequest,
    db: Session = Depends(get_db),
    _perm: SysUser = Depends(require_permission("goods:create")),
):
    if payload.mode not in ("set", "percent"):
        raise HTTPException(status_code=400, detail="mode 只能是 set 或 percent")
    if payload.mode == "set" and payload.value < 0:
        raise HTTPException(status_code=400, detail="售价不能为负数")
    if payload.mode == "percent" and payload.value <= -100:
        raise HTTPException(status_code=400, detail="下调比例不能小于 -100%")

    rows = db.query(Goods).filter(Goods.id.in_(payload.ids), Goods.deleted == 0).all()
    if not rows:
        raise HTTPException(status_code=404, detail="没有找到可操作的商品")
    for row in rows:
        current = float(row.sale_price or 0)
        if payload.mode == "set":
            row.sale_price = round(payload.value, 2)
        else:
            row.sale_price = round(max(0, current * (1 + payload.value / 100)), 2)
    db.commit()
    return {"updated": len(rows), "mode": payload.mode, "value": payload.value}


@router.post("/batch-create", summary="批量导入商品（前端解析 Excel/CSV 后提交）")
def batch_create(
    payload: BatchCreateRequest,
    db: Session = Depends(get_db),
    _perm: SysUser = Depends(require_permission("goods:create")),
):
    created = 0
    skipped: list[dict] = []
    existing_codes = {
        row[0]
        for row in db.query(Goods.goods_code).filter(Goods.deleted == 0).all()
    }
    for index, item in enumerate(payload.items, start=1):
        code = (item.goods_code or "").strip()
        name = (item.name or "").strip()
        if not code or not name:
            skipped.append({"row": index, "reason": "商品编码或名称为空"})
            continue
        if code in existing_codes:
            skipped.append({"row": index, "code": code, "reason": "商品编码已存在"})
            continue
        _check_price(item.purchase_price, item.sale_price)
        db.add(Goods(**{**item.model_dump(), "goods_code": code, "name": name}))
        existing_codes.add(code)
        created += 1
    db.commit()
    return {"created": created, "skipped": skipped, "total": len(payload.items)}


@router.get("/{goods_id}", response_model=GoodsOut, summary="商品详情")
def get_goods(
    goods_id: int,
    db: Session = Depends(get_db),
    _perm: SysUser = Depends(require_permission("goods:view")),
):
    return _get_goods_or_404(db, goods_id)


@router.put("/{goods_id}", response_model=GoodsOut, summary="编辑商品")
def update_goods(
    goods_id: int,
    payload: GoodsUpdate,
    db: Session = Depends(get_db),
    _perm: SysUser = Depends(require_permission("goods:create")),
):
    goods = _get_goods_or_404(db, goods_id)
    data = payload.model_dump(exclude_unset=True)

    new_code = data.get("goods_code")
    if new_code and new_code != goods.goods_code:
        exists = (
            db.query(Goods)
            .filter(Goods.goods_code == new_code, Goods.id != goods.id, Goods.deleted == 0)
            .first()
        )
        if exists:
            raise HTTPException(status_code=400, detail="该商品编码已存在")

    _check_price(data.get("purchase_price"), data.get("sale_price"))

    for field, value in data.items():
        setattr(goods, field, value)
    db.commit()
    db.refresh(goods)
    return goods
