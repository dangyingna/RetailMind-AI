"""认证服务：注册、登录校验、签发 Token。"""

from datetime import datetime

from fastapi import HTTPException
from sqlalchemy.orm import Session

from core.config import settings
from core.deps import get_user_permission_codes, get_user_role_codes
from core.security import create_access_token, hash_password, verify_password
from models.rbac import SysRole, SysUser, TokenOut, UserCreate, UserLogin, UserOut, UserRole


def get_user_by_username(db: Session, username: str) -> SysUser | None:
    return db.query(SysUser).filter(SysUser.username == username, SysUser.deleted == 0).first()


def to_user_out(db: Session, user: SysUser) -> UserOut:
    """把 ORM 用户转成接口返回结构，并带上角色编码、角色 ID、权限编码。"""
    out = UserOut.model_validate(user)
    out.role_codes = get_user_role_codes(db, user.id)
    out.permissions = sorted(get_user_permission_codes(db, user.id))
    role_ids = (
        db.query(UserRole.role_id)
        .join(SysRole, SysRole.id == UserRole.role_id)
        .filter(UserRole.user_id == user.id, SysRole.deleted == 0)
        .all()
    )
    out.role_ids = [row[0] for row in role_ids]
    return out


def register_user(db: Session, payload: UserCreate) -> UserOut:
    if get_user_by_username(db, payload.username):
        raise HTTPException(status_code=400, detail="该账号已存在")

    # 优先用 role_ids（后台用户管理多选），否则回退到单个 role_code
    role_ids = list(payload.role_ids or [])
    if not role_ids:
        role = db.query(SysRole).filter(SysRole.role_code == payload.role_code, SysRole.deleted == 0).first()
        if role is None:
            raise HTTPException(status_code=400, detail=f"角色不存在：{payload.role_code}")
        role_ids = [role.id]

    roles = db.query(SysRole).filter(SysRole.id.in_(role_ids), SysRole.deleted == 0).all()
    if len(roles) != len(set(role_ids)):
        raise HTTPException(status_code=400, detail="存在无效的角色 ID")

    user = SysUser(
        username=payload.username,
        password_hash=hash_password(payload.password),
        real_name=payload.real_name or payload.username,
        employee_no=payload.employee_no,
        phone=payload.phone,
        email=payload.email,
        department=payload.department,
        store_id=payload.store_id,
    )
    db.add(user)
    db.flush()  # 先拿到 user.id，再写关联表
    for role in roles:
        db.add(UserRole(user_id=user.id, role_id=role.id))
    db.commit()
    db.refresh(user)
    return to_user_out(db, user)


def authenticate(db: Session, payload: UserLogin) -> SysUser:
    user = get_user_by_username(db, payload.username)
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="账号或密码错误")
    if user.status != 1:
        raise HTTPException(status_code=403, detail="账号已被禁用")

    user.last_login_at = datetime.now()
    db.commit()
    db.refresh(user)
    return user


def build_token(db: Session, user: SysUser) -> TokenOut:
    role_codes = get_user_role_codes(db, user.id)
    token = create_access_token(subject=str(user.id), extra={"roles": role_codes})
    return TokenOut(
        access_token=token,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=to_user_out(db, user),
    )
