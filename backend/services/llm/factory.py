"""模型工厂：按 .env 里的 LLM_PROVIDER 返回对应客户端。

扩展新模型的步骤：
1. 写一个继承 BaseLLMClient 的类（OpenAI 协议兼容的模型直接复用 OpenAICompatibleClient）；
2. 在下面的 _REGISTRY 里注册一行；
3. 在 .env 里改 LLM_PROVIDER / LLM_BASE_URL / LLM_MODEL。
"""

from functools import lru_cache
from typing import Callable, Dict, List

from core.config import settings
from services.llm.base import BaseLLMClient
from services.llm.deepseek import create_deepseek_client
from services.llm.mock import MockLLMClient
from services.llm.openai_compatible import build_client_from_settings

_REGISTRY: Dict[str, Callable[[], BaseLLMClient]] = {
    "deepseek": create_deepseek_client,
    "openai": lambda: build_client_from_settings("openai"),
    "mock": lambda: MockLLMClient(model=settings.LLM_MODEL),
}


def available_providers() -> List[str]:
    return list(_REGISTRY.keys())


@lru_cache(maxsize=8)
def get_llm_client(provider: str | None = None) -> BaseLLMClient:
    name = (provider or settings.LLM_PROVIDER).lower()
    factory = _REGISTRY.get(name)
    if factory is None:
        raise ValueError(f"不支持的模型提供方：{name}，可选：{available_providers()}")
    return factory()


def chat(messages, provider: str | None = None, **kwargs):
    """业务侧最常用的快捷方法。"""
    return get_llm_client(provider).chat(messages, **kwargs)
