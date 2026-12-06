"""数据库初始化：建库 → 执行建表 SQL → 导入演示数据 → 回查校验。

用法（在 backend 目录下）：
    python scripts/init_db.py            # 建表 + 导入演示数据
    python scripts/init_db.py --no-seed  # 只建表，不导数据
"""

import argparse
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR))

import pymysql  # noqa: E402

from core.config import settings  # noqa: E402

SQL_DIR = Path(BASE_DIR) / "sql"


def split_sql(sql_text: str) -> list[str]:
    """把 SQL 文件按分号切成单条语句，跳过注释和空行。"""
    statements: list[str] = []
    buffer: list[str] = []
    for line in sql_text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("--"):
            continue
        buffer.append(line)
        if stripped.endswith(";"):
            statement = "\n".join(buffer).strip().rstrip(";").strip()
            if statement:
                statements.append(statement)
            buffer = []
    tail = "\n".join(buffer).strip()
    if tail:
        statements.append(tail)
    return statements


def connect(with_database: bool = True):
    return pymysql.connect(
        host=settings.DB_HOST,
        port=settings.DB_PORT,
        user=settings.DB_USER,
        password=settings.DB_PASSWORD,
        database=settings.DB_NAME if with_database else None,
        charset=settings.DB_CHARSET,
        autocommit=True,
    )


def ensure_database() -> None:
    conn = connect(with_database=False)
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                f"CREATE DATABASE IF NOT EXISTS `{settings.DB_NAME}` "
                "DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
    finally:
        conn.close()
    print(f"[1/4] 数据库 `{settings.DB_NAME}` 已就绪")


def run_sql_file(conn, filename: str) -> int:
    path = SQL_DIR / filename
    if not path.exists():
        raise FileNotFoundError(f"找不到 SQL 文件：{path}")
    statements = split_sql(path.read_text(encoding="utf-8"))
    with conn.cursor() as cursor:
        for statement in statements:
            cursor.execute(statement)
    return len(statements)


def report(conn) -> None:
    with conn.cursor() as cursor:
        cursor.execute("SHOW TABLES")
        tables = sorted(row[0] for row in cursor.fetchall())
        print(f"[4/4] 当前共 {len(tables)} 张表")
        for table in tables:
            cursor.execute(f"SELECT COUNT(*) FROM `{table}`")
            count = cursor.fetchone()[0]
            print(f"      {table:<18} {count:>4} 行")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-seed", action="store_true", help="只建表，不导入演示数据")
    args = parser.parse_args()

    print("== RetailMind AI 数据库初始化 ==")
    print(f"连接地址：{settings.database_url_masked}")

    try:
        ensure_database()
        conn = connect()
    except Exception as exc:
        print("[失败] 无法连接 MySQL")
        print(f"原因：{exc}")
        print("请检查：1) MySQL80 服务是否启动  2) .env 中的账号密码")
        return 1

    try:
        count = run_sql_file(conn, "01_schema.sql")
        print(f"[2/4] 建表完成，执行 {count} 条 SQL")
        if args.no_seed:
            print("[3/4] 已跳过演示数据")
        else:
            count = run_sql_file(conn, "02_seed.sql")
            print(f"[3/4] 演示数据导入完成，执行 {count} 条 SQL")
        report(conn)
    except Exception as exc:
        print(f"[失败] 执行 SQL 出错：{exc}")
        return 1
    finally:
        conn.close()

    print("全部完成。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
