"""通用工具：日志、统一响应体、分页参数。"""

import logging
from typing import Any, Dict, Optional


def setup_logging(level: int = logging.INFO) -> None:
    """统一日志格式，方便在控制台看清启动过程。"""
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
        datefmt="%H:%M:%S",
    )


def ok(data: Any = None, message: str = "success") -> Dict[str, Any]:
    """统一成功响应结构：{code, message, data}。"""
    return {"code": 0, "message": message, "data": data}


def fail(message: str, code: int = 1) -> Dict[str, Any]:
    """统一失败响应结构，code 非 0 表示失败。"""
    return {"code": code, "message": message, "data": None}


def page_result(items: Any, total: int, page: int, size: int) -> Dict[str, Any]:
    return {"items": items, "total": total, "page": page, "size": size}


def mask_secret(value: Optional[str], keep: int = 4) -> str:
    """把密钥打码后再输出，避免日志泄露。"""
    if not value:
        return ""
    if len(value) <= keep:
        return "*" * len(value)
    return value[:keep] + "*" * (len(value) - keep)
