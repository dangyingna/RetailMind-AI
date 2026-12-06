"""页面升级所需的表结构迁移（幂等，可重复执行）。

做三件事：
1. 新建 inventory_flow（库存流水）、work_order_comment（工单留言）两张表；
2. goods 表补 image_url（商品预览图）；
3. chat_history 表补 session_title（会话标题）。

用法（在 backend 目录下）：
    .\.venv\Scripts\python.exe scripts\migrate_ui_upgrade.py
"""

import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR))

from sqlalchemy import inspect, text  # noqa: E402

import models  # noqa: E402,F401  导入即注册全部模型
from core.database import Base, engine  # noqa: E402

# 需要补充的普通字段：(表名, 字段名, 建列语句)
NEW_COLUMNS = [
    ("goods", "image_url", "VARCHAR(500) NULL COMMENT '商品预览图地址' AFTER `status`"),
    ("chat_history", "session_title", "VARCHAR(200) NULL COMMENT '会话标题，默认取首个问题' AFTER `session_id`"),
]


def ensure_columns() -> None:
    inspector = inspect(engine)
    existing_tables = set(inspector.get_table_names())
    with engine.begin() as conn:
        for table, column, ddl in NEW_COLUMNS:
            if table not in existing_tables:
                print(f"跳过 {table}.{column}：表不存在")
                continue
            columns = {item["name"] for item in inspector.get_columns(table)}
            if column in columns:
                print(f"已存在 {table}.{column}")
                continue
            conn.execute(text(f"ALTER TABLE `{table}` ADD COLUMN `{column}` {ddl}"))
            print(f"已新增 {table}.{column}")


def ensure_tables() -> None:
    before = set(inspect(engine).get_table_names())
    Base.metadata.create_all(bind=engine)
    after = set(inspect(engine).get_table_names())
    created = sorted(after - before)
    print("新建表：" + (", ".join(created) if created else "无（已存在）"))


def main() -> int:
    ensure_tables()
    ensure_columns()
    print("迁移完成")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
