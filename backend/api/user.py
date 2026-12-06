"""系统管理 - 用户接口：列表、详情、新增、编辑、启停、重置密码、分配角色、删除。

全部接口都需要 system:user 权限点，未授权返回 403。
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from core.database import get_db
from core.deps import require_permission
from models.rbac import (
    PasswordReset,
    RoleIdsUpdate,
    SysUser,
    UserCreate,
    UserOut,
    UserStatusUpdate,
    UserUpdate,
)
from services import user_service

router = APIRouter(prefix="/system/users", tags=["系统管理-用户"])


@router.get("", summary="用户列表（分页，支持姓名/账号/手机号搜索）")
def list_users(
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=100),
    keyword: str | None = None,
    status: int | None = None,
    role_id: int | None = None,
    db: Session = Depends(get_db),
    _perm: SysUser = Depends(require_permission("system:user")),
):
    return user_service.list_users(db, page=page, size=size, keyword=keyword, status=status, role_id=role_id)


@router.post("", response_model=UserOut, summary="新增用户（可同时分配多个角色）")
def create_user(
    payload: UserCreate,
    db: Session = Depends(get_db),
    _perm: SysUser = Depends(require_permission("system:user")),
):
    return user_service.create_user(db, payload)


@router.get("/{user_id}", response_model=UserOut, summary="用户详情")
def get_user(
    user_id: int,
    db: Session = Depends(get_db),
    _perm: SysUser = Depends(require_permission("system:user")),
):
    return user_service.get_user(db, user_id)


@router.put("/{user_id}", response_model=UserOut, summary="编辑用户资料（可重设角色）")
def update_user(
    user_id: int,
    payload: UserUpdate,
    db: Session = Depends(get_db),
    _perm: SysUser = Depends(require_permission("system:user")),
):
    return user_service.update_user(db, user_id, payload)


@router.patch("/{user_id}/status", response_model=UserOut, summary="启用/禁用用户")
def set_status(
    user_id: int,
    payload: UserStatusUpdate,
    db: Session = Depends(get_db),
    _perm: SysUser = Depends(require_permission("system:user")),
):
    return user_service.set_status(db, user_id, payload.status)


@router.post("/{user_id}/reset-password", summary="重置密码")
def reset_password(
    user_id: int,
    payload: PasswordReset,
    db: Session = Depends(get_db),
    _perm: SysUser = Depends(require_permission("system:user")),
):
    return user_service.reset_password(db, user_id, payload.new_password)


@router.put("/{user_id}/roles", response_model=UserOut, summary="分配角色")
def assign_roles(
    user_id: int,
    payload: RoleIdsUpdate,
    db: Session = Depends(get_db),
    _perm: SysUser = Depends(require_permission("system:user")),
):
    return user_service.assign_roles(db, user_id, payload.role_ids)


@router.delete("/{user_id}", summary="删除用户（软删除）")
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(require_permission("system:user")),
):
    return user_service.delete_user(db, user_id, operator_id=current_user.id)
