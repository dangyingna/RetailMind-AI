"""售后工单接口：列表、详情、创建、状态流转、指派、流转日志、内部留言、表单选项。"""

import os
import uuid

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from core.config import settings
from core.database import get_db
from core.deps import get_user_permission_codes, require_any_permission, require_permission
from models.rbac import SysUser
from models.workorder import WorkOrderAssign, WorkOrderCreate, WorkOrderOut, WorkOrderStatusUpdate
from services import workorder_service

router = APIRouter(prefix="/workorder", tags=["工单"])

COMMENT_ATTACHMENT_MAX_MB = 10


@router.get("", summary="工单列表（分页，支持状态/类型/优先级/快捷筛选）")
def list_orders(
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=100),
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
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(require_permission("workorder:view")),
):
    return workorder_service.list_orders(
        db,
        page=page,
        size=size,
        status=status,
        work_type=work_type,
        priority=priority,
        store_id=store_id,
        customer_id=customer_id,
        assignee_id=assignee_id,
        keyword=keyword,
        mine=mine,
        overdue=overdue,
        urgent=urgent,
        current_user_id=current_user.id,
    )


# /options 必须写在 /{order_id} 之前，否则会被动态路由当成 order_id
@router.get("/options", summary="新建工单下拉选项（客户/商品/门店/处理人）")
def options(
    db: Session = Depends(get_db),
    _perm: SysUser = Depends(require_any_permission("workorder:view", "workorder:create")),
):
    return workorder_service.get_options(db)


@router.post("", response_model=WorkOrderOut, summary="创建工单（自动写入创建流转记录）")
def create_order(
    payload: WorkOrderCreate,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(require_permission("workorder:create")),
):
    return workorder_service.create_order(db, payload, creator_id=current_user.id)


# ---------------- 内部留言 / 附件 ----------------


def _save_comment_attachment(file: UploadFile, content: bytes) -> tuple[str, str]:
    """把留言附件存到 data/uploads/workorder，返回（原始文件名, 存储路径）。"""
    original = os.path.basename(file.filename or "附件")
    ext = os.path.splitext(original)[1][:16]
    upload_dir = os.path.join(os.path.abspath(settings.UPLOAD_DIR), "workorder")
    os.makedirs(upload_dir, exist_ok=True)
    target = os.path.join(upload_dir, f"{uuid.uuid4().hex}{ext}")
    with open(target, "wb") as fp:
        fp.write(content)
    return original, target


@router.get("/comments/{comment_id}/attachment", summary="下载工单留言附件")
def download_comment_attachment(
    comment_id: int,
    db: Session = Depends(get_db),
    _perm: SysUser = Depends(require_permission("workorder:view")),
):
    row = workorder_service.get_comment_attachment(db, comment_id)
    if not os.path.exists(row.attachment_path):
        raise HTTPException(status_code=404, detail="附件文件已丢失")
    return FileResponse(
        row.attachment_path,
        filename=row.attachment_name or os.path.basename(row.attachment_path),
        media_type="application/octet-stream",
    )


@router.get("/{order_id}/comments", summary="工单内部留言列表")
def list_comments(
    order_id: int,
    db: Session = Depends(get_db),
    _perm: SysUser = Depends(require_permission("workorder:view")),
):
    return workorder_service.list_comments(db, order_id)


@router.post("/{order_id}/comments", summary="发表内部留言（可选附件）")
async def create_comment(
    order_id: int,
    content: str = Form(""),
    file: UploadFile | None = File(None),
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(require_permission("workorder:view")),
):
    attachment_name = None
    attachment_path = None
    if file is not None:
        data = await file.read()
        if len(data) > COMMENT_ATTACHMENT_MAX_MB * 1024 * 1024:
            raise HTTPException(status_code=400, detail=f"附件不能超过 {COMMENT_ATTACHMENT_MAX_MB}MB")
        attachment_name, attachment_path = _save_comment_attachment(file, data)
    if not content.strip() and not attachment_path:
        raise HTTPException(status_code=400, detail="留言内容不能为空")
    return workorder_service.create_comment(
        db,
        order_id=order_id,
        user_id=current_user.id,
        content=content,
        attachment_name=attachment_name,
        attachment_path=attachment_path,
    )


@router.get("/{order_id}", response_model=WorkOrderOut, summary="工单详情")
def get_order(
    order_id: int,
    db: Session = Depends(get_db),
    _perm: SysUser = Depends(require_permission("workorder:view")),
):
    return workorder_service.get_order(db, order_id)


@router.patch("/{order_id}/status", response_model=WorkOrderOut, summary="更新工单状态（自动写流转记录）")
def update_status(
    order_id: int,
    payload: WorkOrderStatusUpdate,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(require_permission("workorder:assign")),
):
    # 关闭工单需要单独的 workorder:close 权限点
    if payload.status == "closed" and "workorder:close" not in get_user_permission_codes(db, current_user.id):
        raise HTTPException(status_code=403, detail="缺少权限：workorder:close")
    return workorder_service.update_status(
        db, order_id, payload.status, payload.remark, operator=current_user
    )


@router.patch("/{order_id}/assign", response_model=WorkOrderOut, summary="指派处理人（自动写流转记录）")
def assign_order(
    order_id: int,
    payload: WorkOrderAssign,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(require_permission("workorder:assign")),
):
    return workorder_service.assign_order(
        db, order_id, payload.assignee_id, payload.remark, operator=current_user
    )


@router.get("/{order_id}/flows", summary="工单流转日志（按时间正序）")
def list_flows(
    order_id: int,
    db: Session = Depends(get_db),
    _perm: SysUser = Depends(require_permission("workorder:view")),
):
    return workorder_service.list_flows(db, order_id)
