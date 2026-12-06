"""RBAC 权限体系：用户、角色、权限 + 两张关联表。

说明：
- 软删除用 deleted 字段（0 正常 / 1 已删除），所有业务查询默认要过滤 deleted == 0。
- 关联表（user_role / role_permission）用物理删除，因为它们的语义就是「有没有这条关系」，
  加软删除会破坏 (user_id, role_id) 唯一约束，导致同一个角色无法重新授权。
"""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import (
    BigInteger,
    DateTime,
    ForeignKey,
    Index,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from core.database import Base


class SysUser(Base):
    """员工账号表。"""

    __tablename__ = "sys_user"
    __table_args__ = (
        UniqueConstraint("username", name="uk_sys_user_username"),
        UniqueConstraint("employee_no", name="uk_sys_user_employee_no"),
        Index("idx_sys_user_store_id", "store_id"),
        Index("idx_sys_user_status", "status"),
        {"comment": "员工账号表"},
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True, comment="主键")
    username: Mapped[str] = mapped_column(String(64), nullable=False, comment="登录账号")
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False, comment="bcrypt 加密后的密码")
    real_name: Mapped[str] = mapped_column(String(64), nullable=False, server_default="", comment="员工姓名")
    employee_no: Mapped[Optional[str]] = mapped_column(String(32), default=None, comment="工号")
    phone: Mapped[Optional[str]] = mapped_column(String(20), default=None, comment="手机号")
    email: Mapped[Optional[str]] = mapped_column(String(128), default=None, comment="邮箱")
    department: Mapped[Optional[str]] = mapped_column(String(64), default=None, comment="所属部门")
    store_id: Mapped[Optional[int]] = mapped_column(
        BigInteger, ForeignKey("store.id", name="fk_sys_user_store_id"), default=None, comment="所属门店"
    )
    status: Mapped[int] = mapped_column(
        SmallInteger, nullable=False, server_default=text("1"), comment="1 启用 / 0 禁用"
    )
    last_login_at: Mapped[Optional[datetime]] = mapped_column(DateTime, default=None, comment="最后登录时间")
    remark: Mapped[Optional[str]] = mapped_column(String(255), default=None, comment="备注")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )
    deleted: Mapped[int] = mapped_column(
        SmallInteger, nullable=False, server_default=text("0"), comment="软删除：0 正常 / 1 已删除"
    )


class SysRole(Base):
    """角色表：超管 / 店长 / 店员 / 售后……"""

    __tablename__ = "sys_role"
    __table_args__ = (
        UniqueConstraint("role_code", name="uk_sys_role_role_code"),
        {"comment": "角色表"},
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True, comment="主键")
    role_code: Mapped[str] = mapped_column(String(64), nullable=False, comment="角色编码，如 admin")
    role_name: Mapped[str] = mapped_column(String(64), nullable=False, comment="角色名称")
    description: Mapped[Optional[str]] = mapped_column(String(255), default=None, comment="角色说明")
    sort: Mapped[int] = mapped_column(SmallInteger, nullable=False, server_default=text("0"), comment="排序")
    status: Mapped[int] = mapped_column(SmallInteger, nullable=False, server_default=text("1"), comment="1 启用 / 0 禁用")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )
    deleted: Mapped[int] = mapped_column(SmallInteger, nullable=False, server_default=text("0"), comment="软删除标记")


class SysPermission(Base):
    """权限表：菜单、按钮、接口三级权限点，用 parent_id 组成树。"""

    __tablename__ = "sys_permission"
    __table_args__ = (
        UniqueConstraint("perm_code", name="uk_sys_permission_perm_code"),
        Index("idx_sys_permission_parent_id", "parent_id"),
        {"comment": "权限表（菜单/按钮/接口）"},
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True, comment="主键")
    parent_id: Mapped[Optional[int]] = mapped_column(
        BigInteger, ForeignKey("sys_permission.id", name="fk_sys_permission_parent_id"), default=None, comment="上级权限，顶级为 NULL"
    )
    perm_code: Mapped[str] = mapped_column(String(100), nullable=False, comment="权限编码，如 knowledge:create")
    perm_name: Mapped[str] = mapped_column(String(64), nullable=False, comment="权限名称")
    perm_type: Mapped[str] = mapped_column(String(16), nullable=False, server_default="menu", comment="menu 菜单 / button 按钮 / api 接口")
    path: Mapped[Optional[str]] = mapped_column(String(200), default=None, comment="前端路由或接口路径")
    http_method: Mapped[Optional[str]] = mapped_column(String(10), default=None, comment="接口方法 GET/POST…")
    icon: Mapped[Optional[str]] = mapped_column(String(64), default=None, comment="菜单图标")
    sort: Mapped[int] = mapped_column(SmallInteger, nullable=False, server_default=text("0"), comment="排序")
    status: Mapped[int] = mapped_column(SmallInteger, nullable=False, server_default=text("1"), comment="1 启用 / 0 禁用")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )
    deleted: Mapped[int] = mapped_column(SmallInteger, nullable=False, server_default=text("0"), comment="软删除标记")


class UserRole(Base):
    """用户-角色关联表（物理删除）。"""

    __tablename__ = "user_role"
    __table_args__ = (
        UniqueConstraint("user_id", "role_id", name="uk_user_role_user_role"),
        Index("idx_user_role_role_id", "role_id"),
        {"comment": "用户角色关联表"},
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True, comment="主键")
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("sys_user.id", name="fk_user_role_user_id", ondelete="CASCADE"), nullable=False
    )
    role_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("sys_role.id", name="fk_user_role_role_id", ondelete="CASCADE"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())


class RolePermission(Base):
    """角色-权限关联表（物理删除）。"""

    __tablename__ = "role_permission"
    __table_args__ = (
        UniqueConstraint("role_id", "permission_id", name="uk_role_permission_role_perm"),
        Index("idx_role_permission_permission_id", "permission_id"),
        {"comment": "角色权限关联表"},
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True, comment="主键")
    role_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("sys_role.id", name="fk_role_permission_role_id", ondelete="CASCADE"), nullable=False
    )
    permission_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("sys_permission.id", name="fk_role_permission_permission_id", ondelete="CASCADE"),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())


# ---------------- Pydantic schema ----------------


class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=64)
    password: str = Field(min_length=6, max_length=64)
    real_name: str = ""
    employee_no: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    department: Optional[str] = None
    store_id: Optional[int] = None
    # 两种传角色方式：老接口用 role_code，后台用户管理用 role_ids（可多选）
    role_code: str = "staff"
    role_ids: List[int] = []


class UserUpdate(BaseModel):
    """编辑用户资料；role_ids 传 None 表示不改角色，传 [] 表示清空角色。"""

    real_name: Optional[str] = None
    employee_no: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    department: Optional[str] = None
    store_id: Optional[int] = None
    remark: Optional[str] = None
    role_ids: Optional[List[int]] = None


class UserStatusUpdate(BaseModel):
    status: int = Field(ge=0, le=1, description="1 启用 / 0 禁用")


class PasswordReset(BaseModel):
    new_password: str = Field(min_length=6, max_length=64)


class RoleIdsUpdate(BaseModel):
    role_ids: List[int] = []


class PermissionIdsUpdate(BaseModel):
    permission_ids: List[int] = []


class UserLogin(BaseModel):
    username: str
    password: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    real_name: str = ""
    employee_no: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    department: Optional[str] = None
    store_id: Optional[int] = None
    status: int = 1
    role_codes: List[str] = []
    role_ids: List[int] = []
    permissions: List[str] = []
    last_login_at: Optional[datetime] = None
    created_at: Optional[datetime] = None
    remark: Optional[str] = None


class RoleCreate(BaseModel):
    role_code: str = Field(min_length=2, max_length=64)
    role_name: str = Field(min_length=1, max_length=64)
    description: Optional[str] = None
    sort: int = 0


class RoleUpdate(BaseModel):
    role_name: Optional[str] = None
    description: Optional[str] = None
    sort: Optional[int] = None
    status: Optional[int] = Field(default=None, ge=0, le=1)


class RoleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    role_code: str
    role_name: str
    description: Optional[str] = None
    sort: int = 0
    status: int = 1
    user_count: int = 0
    permission_ids: List[int] = []
    created_at: Optional[datetime] = None


class PermissionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    parent_id: Optional[int] = None
    perm_code: str
    perm_name: str
    perm_type: str = "menu"
    path: Optional[str] = None
    http_method: Optional[str] = None
    icon: Optional[str] = None
    sort: int = 0
    status: int = 1
    children: List["PermissionOut"] = []


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserOut
