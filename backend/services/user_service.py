"""用户管理服务：列表、详情、新增、编辑、启停、重置密码、分配角色、软删除。"""

from fastapi import HTTPException
from sqlalchemy import or_
from sqlalchemy.orm import Session

from core.security import hash_password
from models.rbac import SysRole, SysUser, UserCreate, UserRole, UserUpdate
from services import auth_service
from utils.common import page_result


def _get_user_or_404(db: Session, user_id: int) -> SysUser:
    user = db.get(SysUser, user_id)
    if user is None or user.deleted == 1:
        raise HTTPException(status_code=404, detail="用户不存在")
    return user


def _check_roles_exist(db: Session, role_ids: list[int]) -> list[SysRole]:
    roles = db.query(SysRole).filter(SysRole.id.in_(role_ids), SysRole.deleted == 0).all()
    if len(roles) != len(set(role_ids)):
        raise HTTPException(status_code=400, detail="存在无效的角色 ID")
    return roles


def list_users(
    db: Session,
    page: int = 1,
    size: int = 10,
    keyword: str | None = None,
    status: int | None = None,
    role_id: int | None = None,
):
    query = db.query(SysUser).filter(SysUser.deleted == 0)
    if keyword:
        like = f"%{keyword}%"
        query = query.filter(
            or_(SysUser.username.like(like), SysUser.real_name.like(like), SysUser.phone.like(like))
        )
    if status is not None:
        query = query.filter(SysUser.status == status)
    if role_id:
        query = query.join(UserRole, UserRole.user_id == SysUser.id).filter(UserRole.role_id == role_id)
    query = query.order_by(SysUser.id)
    total = query.count()
    items = query.offset((page - 1) * size).limit(size).all()
    return page_result([auth_service.to_user_out(db, u) for u in items], total, page, size)


def get_user(db: Session, user_id: int):
    return auth_service.to_user_out(db, _get_user_or_404(db, user_id))


def create_user(db: Session, payload: UserCreate):
    return auth_service.register_user(db, payload)


def update_user(db: Session, user_id: int, payload: UserUpdate):
    user = _get_user_or_404(db, user_id)

    data = payload.model_dump(exclude_unset=True)
    role_ids = data.pop("role_ids", None)
    for field, value in data.items():
        setattr(user, field, value)

    # role_ids 有传才改角色：None 表示不动，[] 表示清空
    if role_ids is not None:
        if role_ids:
            _check_roles_exist(db, role_ids)
        db.query(UserRole).filter(UserRole.user_id == user.id).delete(synchronize_session=False)
        for role_id in set(role_ids):
            db.add(UserRole(user_id=user.id, role_id=role_id))

    db.commit()
    db.refresh(user)
    return auth_service.to_user_out(db, user)


def set_status(db: Session, user_id: int, status: int):
    user = _get_user_or_404(db, user_id)
    if user.username == "admin" and status == 0:
        raise HTTPException(status_code=400, detail="内置 admin 账号不允许禁用")
    user.status = status
    db.commit()
    db.refresh(user)
    return auth_service.to_user_out(db, user)


def reset_password(db: Session, user_id: int, new_password: str):
    user = _get_user_or_404(db, user_id)
    user.password_hash = hash_password(new_password)
    db.commit()
    return {"user_id": user.id, "message": "密码已重置"}


def assign_roles(db: Session, user_id: int, role_ids: list[int]):
    user = _get_user_or_404(db, user_id)
    if role_ids:
        _check_roles_exist(db, role_ids)
    db.query(UserRole).filter(UserRole.user_id == user.id).delete(synchronize_session=False)
    for role_id in set(role_ids):
        db.add(UserRole(user_id=user.id, role_id=role_id))
    db.commit()
    return auth_service.to_user_out(db, user)


def delete_user(db: Session, user_id: int, operator_id: int):
    user = _get_user_or_404(db, user_id)
    if user.id == operator_id:
        raise HTTPException(status_code=400, detail="不能删除当前登录的账号")
    if user.username == "admin":
        raise HTTPException(status_code=400, detail="内置 admin 账号不允许删除")

    user.deleted = 1
    # 用户删了，角色关系一起清掉，避免角色列表里人数对不上
    db.query(UserRole).filter(UserRole.user_id == user.id).delete(synchronize_session=False)
    db.commit()
    return {"user_id": user.id, "message": "用户已删除"}
