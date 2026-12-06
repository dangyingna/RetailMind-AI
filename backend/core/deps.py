"""请求依赖：数据库会话、当前登录用户、角色校验（RBAC）。"""

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from core.database import get_db
from core.security import decode_access_token
from models.rbac import SysRole, SysUser, UserRole

bearer_scheme = HTTPBearer(auto_error=False)


def get_user_role_codes(db: Session, user_id: int):
    """查用户拥有的角色编码，如 ["admin"]。"""
    rows = (
        db.query(SysRole.role_code)
        .join(UserRole, UserRole.role_id == SysRole.id)
        .filter(UserRole.user_id == user_id, SysRole.deleted == 0, SysRole.status == 1)
        .all()
    )
    return [row[0] for row in rows]


def get_user_permission_codes(db: Session, user_id: int):
    """查用户最终拥有的权限编码（用户 → 角色 → 权限）。"""
    from models.rbac import RolePermission, SysPermission

    rows = (
        db.query(SysPermission.perm_code)
        .join(RolePermission, RolePermission.permission_id == SysPermission.id)
        .join(UserRole, UserRole.role_id == RolePermission.role_id)
        .filter(UserRole.user_id == user_id, SysPermission.deleted == 0, SysPermission.status == 1)
        .distinct()
        .all()
    )
    return [row[0] for row in rows]


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> SysUser:
    """从请求头 Authorization: Bearer xxx 中解析出当前用户。"""
    if credentials is None:
        raise HTTPException(status_code=401, detail="未登录或缺少 Token")
    try:
        payload = decode_access_token(credentials.credentials)
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token 已过期，请重新登录")
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Token 无效")

    user = db.get(SysUser, int(payload.get("sub", 0)))
    if user is None or user.deleted == 1:
        raise HTTPException(status_code=401, detail="用户不存在")
    if user.status != 1:
        raise HTTPException(status_code=403, detail="账号已被禁用")
    return user


def require_roles(*role_codes: str):
    """角色校验：用法 Depends(require_roles("admin", "manager"))。"""

    def _checker(
        current_user: SysUser = Depends(get_current_user),
        db: Session = Depends(get_db),
    ) -> SysUser:
        if role_codes:
            owned = set(get_user_role_codes(db, current_user.id))
            if not owned.intersection(role_codes):
                raise HTTPException(status_code=403, detail="当前角色无权限访问该接口")
        return current_user

    return _checker


def require_permission(perm_code: str):
    """权限点校验：用法 Depends(require_permission("knowledge:create"))。"""

    def _checker(
        current_user: SysUser = Depends(get_current_user),
        db: Session = Depends(get_db),
    ) -> SysUser:
        if perm_code not in get_user_permission_codes(db, current_user.id):
            raise HTTPException(status_code=403, detail=f"缺少权限：{perm_code}")
        return current_user

    return _checker


def require_any_permission(*perm_codes: str):
    """满足任意一个权限点即可通过，用于「角色管理页也要能读权限树」这类场景。"""

    def _checker(
        current_user: SysUser = Depends(get_current_user),
        db: Session = Depends(get_db),
    ) -> SysUser:
        if perm_codes:
            owned = set(get_user_permission_codes(db, current_user.id))
            if not owned.intersection(perm_codes):
                raise HTTPException(status_code=403, detail=f"缺少权限：{' / '.join(perm_codes)}")
        return current_user

    return _checker
