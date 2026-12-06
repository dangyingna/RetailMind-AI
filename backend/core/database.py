"""数据库连接层：引擎、会话、建表、连通性检测。"""

import logging
from typing import Generator

from sqlalchemy import MetaData, create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from core.config import settings

logger = logging.getLogger(__name__)


class Base(DeclarativeBase):
    """所有 ORM 模型的父类，建表时以它为总入口。

    统一约束命名规则，导出的建表 SQL 里主键、外键、唯一键、索引都是可读名字，
    不会出现 MySQL 自动生成的 xxx_ibfk_1 这种看不懂的名字。
    """

    metadata = MetaData(
        naming_convention={
            "ix": "idx_%(table_name)s_%(column_0_N_name)s",
            "uq": "uk_%(table_name)s_%(column_0_N_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
            "fk": "fk_%(table_name)s_%(column_0_name)s",
            "pk": "pk_%(table_name)s",
        }
    )


engine = create_engine(
    settings.database_url,
    echo=settings.DB_ECHO,
    pool_pre_ping=True,  # 取连接前先探活，避免 MySQL 空闲断连报错
    pool_recycle=3600,
    future=True,
)

SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False,
)


def get_db() -> Generator[Session, None, None]:
    """FastAPI 依赖：每个请求拿一个数据库会话，用完自动关闭。"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def test_connection() -> dict:
    """测试数据库连通性。

    返回结构化结果而不是直接抛异常，方便被健康检查接口和脚本复用。
    """
    try:
        with engine.connect() as conn:
            mysql_version = conn.execute(text("SELECT VERSION()")).scalar()
            current_db = conn.execute(text("SELECT DATABASE()")).scalar()
        return {
            "connected": True,
            "mysql_version": mysql_version,
            "database": current_db,
            "url": settings.database_url_masked,
        }
    except Exception as exc:  # 连接失败要把原因原样带出去，方便排查
        return {
            "connected": False,
            "error": str(exc),
            "url": settings.database_url_masked,
        }


def init_tables() -> None:
    """按 ORM 模型创建所有表。

    骨架阶段用 create_all 最省事；正式迭代时应换成 Alembic 迁移工具管理表结构变更。
    """
    import models  # noqa: F401  导入是为了让所有模型注册到 Base.metadata

    Base.metadata.create_all(bind=engine)
    logger.info("数据库表已创建/校验完成：%s", ", ".join(Base.metadata.tables.keys()))
