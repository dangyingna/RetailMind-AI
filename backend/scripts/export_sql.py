"""从 SQLAlchemy 模型导出 MySQL 建表 SQL。

用法（在 backend 目录下）：
    python scripts/export_sql.py

输出：backend/sql/01_schema.sql
改了模型后重新跑一次，SQL 和代码就永远对得上。
"""

import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR))

from sqlalchemy.dialects import mysql  # noqa: E402
from sqlalchemy.schema import CreateIndex, CreateTable  # noqa: E402

import models  # noqa: E402,F401  导入即注册全部表
from core.config import settings  # noqa: E402
from core.database import Base  # noqa: E402

# 上一版骨架遗留的表名，重建时一并清掉
LEGACY_TABLES = ["users", "knowledge_docs", "knowledge_chunks", "work_orders"]


def render_schema() -> str:
    dialect = mysql.dialect()
    tables = list(Base.metadata.sorted_tables)  # 已按外键依赖排好建表顺序

    lines = [
        "-- ================================================================",
        "-- RetailMind AI 数据库建表脚本（由 SQLAlchemy 模型自动导出，请勿手改）",
        "-- 重新生成：python scripts/export_sql.py",
        f"-- 数据库：{settings.DB_NAME}    共 {len(tables)} 张表",
        "-- ================================================================",
        "SET NAMES utf8mb4;",
        "SET FOREIGN_KEY_CHECKS = 0;",
        "",
        "-- ---------- 清理旧表 ----------",
    ]
    for name in LEGACY_TABLES:
        lines.append(f"DROP TABLE IF EXISTS `{name}`;")
    for table in reversed(tables):
        lines.append(f"DROP TABLE IF EXISTS `{table.name}`;")

    lines += ["", "SET FOREIGN_KEY_CHECKS = 1;", "", "-- ---------- 建表 ----------", ""]

    for table in tables:
        comment = table.comment or table.name
        lines.append(f"-- {table.name}：{comment}")
        ddl = str(CreateTable(table).compile(dialect=dialect)).strip()
        lines.append(f"{ddl};")
        for index in sorted(table.indexes, key=lambda item: item.name or ""):
            lines.append(f"{str(CreateIndex(index).compile(dialect=dialect)).strip()};")
        lines.append("")

    lines.append(f"-- 共 {len(tables)} 张表：{', '.join(t.name for t in tables)}")
    return "\n".join(lines)


def main() -> int:
    output = Path(BASE_DIR) / "sql" / "01_schema.sql"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(render_schema(), encoding="utf-8")
    print(f"已生成：{output}")
    print(f"表数量：{len(Base.metadata.sorted_tables)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
