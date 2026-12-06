"""大模型客户端层：统一接口 + 多实现，换模型只改配置。"""

from services.llm.base import BaseLLMClient, ChatResult, LLMNotConfiguredError
from services.llm.factory import available_providers, get_llm_client

__all__ = [
    "BaseLLMClient",
    "ChatResult",
    "LLMNotConfiguredError",
    "available_providers",
    "get_llm_client",
]
