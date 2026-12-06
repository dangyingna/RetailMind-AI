"""NL2SQL 服务：让大模型把自然语言翻译成只读 SQL，校验后执行。

安全策略（很重要）：
- 只允许 SELECT / WITH 开头的单条语句；
- 禁止 insert/update/delete/drop 等写操作；
- 只允许查询白名单业务表；
- 禁止读取密码字段；
- 外层强制包一层 LIMIT，避免一次查出过多数据。
"""

import json
import re
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Dict, List, Tuple

from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session

MAX_ROWS = 100

ALLOWED_TABLES = {
    "goods",
    "orders",
    "order_item",
    "customer",
    "store",
    "inventory",
    "work_order",
    "work_order_flow",
    "sys_user",
    "ai_call_log",
    "chat_history",
}

FORBIDDEN_KEYWORDS = re.compile(
    r"\b(insert|update|delete|drop|alter|truncate|create|replace|grant|revoke|call|execute|load_file|outfile)\b",
    re.IGNORECASE,
)
TABLE_PATTERN = re.compile(r"\b(?:from|join)\s+`?([a-zA-Z_][\w]*)`?", re.IGNORECASE)

SCHEMA_PROMPT = """你是 RetailMind AI 零售平台的数据分析助手，负责把用户问题翻译成 MySQL 8.0 查询。

可用表结构（所有表都有 deleted 字段，0 表示有效数据，查询时必须加 deleted = 0）：
1. goods 商品：id, goods_code 编码, name 名称, category 分类, brand 品牌, spec 规格, unit 单位, purchase_price 进货价, sale_price 销售价, status 1在售/0下架
2. orders 订单：id, order_no 订单号, customer_id, store_id, total_amount 商品总额, discount_amount 优惠金额, pay_amount 实付金额, pay_type wechat/alipay/cash/card, status pending/paid/shipped/completed/refunded/cancelled, pay_at 支付时间, created_at 下单时间
3. order_item 订单明细：id, order_id, goods_id, goods_code, goods_name, quantity 数量, unit_price 单价, amount 小计, created_at
4. customer 客户：id, customer_no 客户编号, name 姓名, gender male/female/unknown, phone, member_level normal/silver/gold/platinum, points 积分, store_id, status
5. store 门店：id, store_code, store_name 门店名称, province, city, address, manager_name 店长, status
6. inventory 库存：id, goods_id, store_id, quantity 当前库存, safety_stock 安全库存, updated_at
7. work_order 售后工单：id, work_no 工单号, order_id, store_id, customer_id, goods_id, work_type return/exchange/repair/complaint/other, title 标题, status pending/processing/resolved/closed/cancelled, priority low/normal/high/urgent, creator_id, assignee_id, created_at, finished_at
8. work_order_flow 工单流转：id, work_order_id, action 动作, from_status, to_status, operator_id, remark, created_at
9. sys_user 员工：id, username 账号, real_name 姓名, department 部门, store_id（禁止查询任何密码字段）
10. ai_call_log AI调用日志：id, user_id, scene 场景, model_name, prompt_tokens, completion_tokens, total_tokens, latency_ms, success 1成功/0失败, created_at
11. chat_history 问答历史：id, user_id, kb_id, question, answer, total_tokens, created_at

生成规则：
- 只生成一条 SELECT 语句，不要分号，不要注释；
- 明细类结果加 LIMIT 100，聚合类可不加；
- 字段尽量用中文别名，例如 COUNT(*) AS 商品数量；
- 金额用 ROUND(x, 2)，日期用 DATE_FORMAT(created_at, '%Y-%m-%d')；
- 涉及多表时用明确的 JOIN 条件；
- 只输出 JSON，格式：{"sql": "SELECT ...", "explanation": "一句话中文说明"}
"""


def build_messages(question: str) -> List[Dict[str, str]]:
    return [
        {"role": "system", "content": SCHEMA_PROMPT},
        {"role": "user", "content": question},
    ]


def parse_model_output(content: str) -> Tuple[str, str]:
    """从模型返回里取出 SQL 和说明，兼容 ```json 代码块和纯 SQL。"""
    raw = (content or "").strip()
    fence = re.search(r"```(?:json|sql)?\s*(.*?)```", raw, re.DOTALL)
    if fence:
        raw = fence.group(1).strip()

    try:
        data = json.loads(raw)
        return (data.get("sql") or "").strip(), (data.get("explanation") or "").strip()
    except json.JSONDecodeError:
        # 模型没按 JSON 输出时，把整段当 SQL，说明留空
        return raw, ""


def validate_sql(sql: str) -> str:
    statement = (sql or "").strip()
    if statement.endswith(";"):
        statement = statement[:-1].strip()
    if not statement:
        raise HTTPException(status_code=400, detail="模型没有生成有效的 SQL")

    lowered = statement.lower()
    if not (lowered.startswith("select") or lowered.startswith("with")):
        raise HTTPException(status_code=400, detail="只允许生成 SELECT 查询语句")
    if ";" in statement:
        raise HTTPException(status_code=400, detail="只允许执行单条 SQL 语句")
    if FORBIDDEN_KEYWORDS.search(lowered):
        raise HTTPException(status_code=400, detail="SQL 中包含不允许的写操作，已拦截")
    if "password" in lowered:
        raise HTTPException(status_code=400, detail="不允许查询密码等敏感字段")

    tables = {name.lower() for name in TABLE_PATTERN.findall(lowered)}
    illegal = tables - ALLOWED_TABLES
    if illegal:
        raise HTTPException(
            status_code=400, detail=f"不允许查询这些表：{', '.join(sorted(illegal))}，请换个问法"
        )
    return statement


def _convert(value: Any) -> Any:
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(value, date):
        return value.isoformat()
    return value


def execute_sql(db: Session, sql: str) -> Tuple[List[str], List[Dict[str, Any]]]:
    """外层再包一层 LIMIT，防止生成的 SQL 没限量把库拖慢。"""
    wrapped = f"SELECT * FROM ({sql}) AS nl2sql_result LIMIT {MAX_ROWS}"
    result = db.execute(text(wrapped))
    columns = list(result.keys())
    rows = [{key: _convert(value) for key, value in row.items()} for row in result.mappings()]
    return columns, rows
