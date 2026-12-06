"""认证接口：注册、登录、当前用户、权限码。"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from core.database import get_db
from core.deps import get_current_user, get_user_permission_codes
from models.rbac import SysUser, TokenOut, UserCreate, UserLogin, UserOut
from services import auth_service

router = APIRouter(prefix="/auth", tags=["认证"])


@router.post("/register", response_model=UserOut, summary="注册员工账号（需指定已存在的角色编码）")
def register(payload: UserCreate, db: Session = Depends(get_db)):
    return auth_service.register_user(db, payload)


@router.post("/login", response_model=TokenOut, summary="账号密码登录")
def login(payload: UserLogin, db: Session = Depends(get_db)):
    user = auth_service.authenticate(db, payload)
    return auth_service.build_token(db, user)


@router.get("/me", response_model=UserOut, summary="获取当前登录用户")
def me(current_user: SysUser = Depends(get_current_user), db: Session = Depends(get_db)):
    return auth_service.to_user_out(db, current_user)


@router.get("/permissions", summary="当前用户拥有的权限编码")
def permissions(current_user: SysUser = Depends(get_current_user), db: Session = Depends(get_db)):
    return {
        "user_id": current_user.id,
        "permissions": get_user_permission_codes(db, current_user.id),
    }
