"""本地模拟客户端：没有 API Key 时用来验证整条调用链路是否通畅。"""

from typing import Any, Dict, List, Optional

from services.llm.base import BaseLLMClient, ChatResult


class MockLLMClient(BaseLLMClient):
    provider = "mock"

    def __init__(self, model: str = "mock-model"):
        self.model = model

    def chat(
        self,
        messages: List[Dict[str, str]],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> ChatResult:
        last_user = next((m["content"] for m in reversed(messages) if m.get("role") == "user"), "")
        content = (
            "[模拟返回] 已收到你的问题：" + last_user[:80] + "\n"
            "当前使用 mock 模型，说明后端调用链路正常。"
            "把 .env 里的 LLM_PROVIDER 改成 deepseek 并填好 LLM_API_KEY，即可切到真实模型。"
        )
        usage: Dict[str, Any] = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}
        return ChatResult(content=content, model=self.model, provider=self.provider, usage=usage)
