"""DeepSeek 客户端。

DeepSeek 的接口兼容 OpenAI 协议，所以直接复用通用实现，
模型名称与地址都从 .env 读取（LLM_MODEL / LLM_BASE_URL）。
"""

from services.llm.openai_compatible import OpenAICompatibleClient, build_client_from_settings


class DeepSeekClient(OpenAICompatibleClient):
    provider = "deepseek"


def create_deepseek_client() -> DeepSeekClient:
    base = build_client_from_settings("deepseek")
    client = DeepSeekClient(
        provider="deepseek",
        api_key=base.api_key,
        base_url=base.base_url,
        model=base.model,
        temperature=base.default_temperature,
        max_tokens=base.default_max_tokens,
        timeout=base.timeout,
    )
    return client
