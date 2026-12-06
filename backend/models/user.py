"""兼容入口：用户模型已统一到 models/rbac.py（表名 sys_user）。

保留本文件只是为了不打断旧代码里的 `from models.user import ...` 引用，
新代码请直接从 models.rbac 导入。
"""

from models.rbac import SysUser, TokenOut, UserCreate, UserLogin, UserOut

__all__ = ["SysUser", "UserCreate", "UserLogin", "UserOut", "TokenOut"]
