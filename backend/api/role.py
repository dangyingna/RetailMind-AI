"""系统管理 - 角色与权限接口。

- 角色增删改、绑定权限：需要 system:role
- 权限列表/权限树：system:role 或 system:permission 任一即可（角色配置页要读权限树）
- 删除角色时若仍有用户绑定，直接拒绝并提示剩余人数
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from core.database import get_db
from core.deps import require_any_permission, require_permission
from models.rbac import PermissionIdsUpdate, RoleCreate, RoleOut, RoleUpdate, SysUser
from services import role_service

router = APIRouter(prefix="/system", tags=["系统管理-角色/权限"])


@router.get("/roles", response_model=list[RoleOut], summary="角色列表（带绑定人数与权限 ID）")
def list_roles(
    db: Session = Depends(get_db),
    _perm: SysUser = Depends(require_permission("system:role")),
):
    return role_service.list_roles(db)


@router.post("/roles", response_model=RoleOut, summary="新增角色")
def create_role(
    payload: RoleCreate,
    db: Session = Depends(get_db),
    _perm: SysUser = Depends(require_permission("system:role")),
):
    return role_service.create_role(db, payload)


@router.put("/roles/{role_id}", response_model=RoleOut, summary="编辑角色")
def update_role(
    role_id: int,
    payload: RoleUpdate,
    db: Session = Depends(get_db),
    _perm: SysUser = Depends(require_permission("system:role")),
):
    return role_service.update_role(db, role_id, payload)


@router.delete("/roles/{role_id}", summary="删除角色（仍有用户绑定时拒绝）")
def delete_role(
    role_id: int,
    db: Session = Depends(get_db),
    _perm: SysUser = Depends(require_permission("system:role")),
):
    return role_service.delete_role(db, role_id)


@router.put("/roles/{role_id}/permissions", response_model=RoleOut, summary="给角色绑定权限（整体覆盖）")
def bind_permissions(
    role_id: int,
    payload: PermissionIdsUpdate,
    db: Session = Depends(get_db),
    _perm: SysUser = Depends(require_permission("system:role")),
):
    return role_service.bind_permissions(db, role_id, payload.permission_ids)


@router.get("/permissions", summary="权限列表（扁平）")
def list_permissions(
    db: Session = Depends(get_db),
    _perm: SysUser = Depends(require_any_permission("system:role", "system:permission")),
):
    return role_service.list_permissions(db)


@router.get("/permissions/tree", summary="权限列表（树形，给角色权限配置页用）")
def permission_tree(
    db: Session = Depends(get_db),
    _perm: SysUser = Depends(require_any_permission("system:role", "system:permission")),
):
    return role_service.permission_tree(db)
