"""角色与权限管理服务：角色增删改、绑定权限、权限列表/权限树。"""

from fastapi import HTTPException
from sqlalchemy.orm import Session

from models.rbac import (
    PermissionOut,
    RoleCreate,
    RoleOut,
    RolePermission,
    RoleUpdate,
    SysPermission,
    SysRole,
    UserRole,
)


def _get_role_or_404(db: Session, role_id: int) -> SysRole:
    role = db.get(SysRole, role_id)
    if role is None or role.deleted == 1:
        raise HTTPException(status_code=404, detail="角色不存在")
    return role


def _to_role_out(db: Session, role: SysRole) -> RoleOut:
    out = RoleOut.model_validate(role)
    out.user_count = db.query(UserRole).filter(UserRole.role_id == role.id).count()
    out.permission_ids = [
        row[0] for row in db.query(RolePermission.permission_id).filter(RolePermission.role_id == role.id).all()
    ]
    return out


def list_roles(db: Session):
    roles = db.query(SysRole).filter(SysRole.deleted == 0).order_by(SysRole.sort, SysRole.id).all()
    return [_to_role_out(db, role) for role in roles]


def create_role(db: Session, payload: RoleCreate):
    if db.query(SysRole).filter(SysRole.role_code == payload.role_code).first():
        raise HTTPException(status_code=400, detail="该角色编码已存在")
    role = SysRole(**payload.model_dump())
    db.add(role)
    db.commit()
    db.refresh(role)
    return _to_role_out(db, role)


def update_role(db: Session, role_id: int, payload: RoleUpdate):
    role = _get_role_or_404(db, role_id)
    data = payload.model_dump(exclude_unset=True)
    if role.role_code == "admin" and data.get("status") == 0:
        raise HTTPException(status_code=400, detail="内置 admin 角色不允许禁用")
    for field, value in data.items():
        setattr(role, field, value)
    db.commit()
    db.refresh(role)
    return _to_role_out(db, role)


def delete_role(db: Session, role_id: int):
    role = _get_role_or_404(db, role_id)
    if role.role_code == "admin":
        raise HTTPException(status_code=400, detail="内置 admin 角色不允许删除")

    user_count = db.query(UserRole).filter(UserRole.role_id == role.id).count()
    if user_count > 0:
        raise HTTPException(status_code=400, detail=f"该角色仍绑定 {user_count} 个用户，请先解除绑定后再删除")

    role.deleted = 1
    db.query(RolePermission).filter(RolePermission.role_id == role.id).delete(synchronize_session=False)
    db.commit()
    return {"role_id": role.id, "message": "角色已删除"}


def bind_permissions(db: Session, role_id: int, permission_ids: list[int]):
    role = _get_role_or_404(db, role_id)
    if permission_ids:
        valid = (
            db.query(SysPermission.id)
            .filter(SysPermission.id.in_(permission_ids), SysPermission.deleted == 0)
            .all()
        )
        if len(valid) != len(set(permission_ids)):
            raise HTTPException(status_code=400, detail="存在无效的权限 ID")

    db.query(RolePermission).filter(RolePermission.role_id == role.id).delete(synchronize_session=False)
    for permission_id in set(permission_ids):
        db.add(RolePermission(role_id=role.id, permission_id=permission_id))
    db.commit()
    return _to_role_out(db, role)


def _all_permissions(db: Session) -> list[SysPermission]:
    return (
        db.query(SysPermission)
        .filter(SysPermission.deleted == 0, SysPermission.status == 1)
        .order_by(SysPermission.sort, SysPermission.id)
        .all()
    )


def list_permissions(db: Session):
    return [PermissionOut.model_validate(p) for p in _all_permissions(db)]


def permission_tree(db: Session):
    """把扁平权限列表拼成树，给前端角色权限配置页的勾选框用。"""
    nodes = {p.id: PermissionOut.model_validate(p) for p in _all_permissions(db)}
    tree: list[PermissionOut] = []
    for permission in _all_permissions(db):
        node = nodes[permission.id]
        parent = nodes.get(permission.parent_id) if permission.parent_id else None
        if parent is None:
            tree.append(node)
        else:
            parent.children.append(node)
    return tree
