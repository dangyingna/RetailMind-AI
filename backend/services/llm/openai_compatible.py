"""OpenAI 协议兼容的通用客户端。

DeepSeek、通义千问、Moonshot 等国内模型大多兼容 OpenAI 的 /chat/completions 协议，
所以这里用同一套代码，只靠 base_url + model 区分。
"""

from typing import Any, Dict, List, Optional

from core.config import settings
from services.llm.base import BaseLLMClient, ChatResult, LLMNotConfiguredError


class OpenAICompatibleClient(BaseLLMClient):
    def __init__(
        self,
        provider: str,
        api_key: str,
        base_url: str,
        model: str,
        temperature: float = 0.3,
        max_tokens: int = 1024,
        timeout: int = 60,
    ):
        self.provider = provider
        self.api_key = api_key
        self.base_url = base_url
        self.model = model
        self.default_temperature = temperature
        self.default_max_tokens = max_tokens
        self.timeout = timeout

    @property
    def configured(self) -> bool:
        return bool(self.api_key)

    def _client(self):
        from openai import OpenAI

        return OpenAI(api_key=self.api_key, base_url=self.base_url, timeout=self.timeout)

    def chat(
        self,
        messages: List[Dict[str, str]],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> ChatResult:
        if not self.configured:
            raise LLMNotConfiguredError(
                f"未配置 {self.provider} 的 API Key，请在 .env 中填写 LLM_API_KEY"
            )

        response = self._client().chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=self.default_temperature if temperature is None else temperature,
            max_tokens=self.default_max_tokens if max_tokens is None else max_tokens,
        )

        choice = response.choices[0]
        usage: Dict[str, Any] = response.usage.model_dump() if response.usage else {}
        return ChatResult(
            content=choice.message.content or "",
            model=response.model or self.model,
            provider=self.provider,
            usage=usage,
        )


def build_client_from_settings(provider: str) -> OpenAICompatibleClient:
    """用 .env 里的 LLM_* 配置构造客户端。"""
    return OpenAICompatibleClient(
        provider=provider,
        api_key=settings.LLM_API_KEY,
        base_url=settings.LLM_BASE_URL,
        model=settings.LLM_MODEL,
        temperature=settings.LLM_TEMPERATURE,
        max_tokens=settings.LLM_MAX_TOKENS,
        timeout=settings.LLM_TIMEOUT,
    )
