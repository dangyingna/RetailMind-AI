"""大模型客户端抽象基类。

所有模型实现（DeepSeek / 通义 / OpenAI / 本地模型）都继承 BaseLLMClient，
业务代码只依赖这个接口，不依赖任何厂商 SDK。
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


class LLMNotConfiguredError(RuntimeError):
    """未配置模型密钥时抛出，接口层可以据此返回友好提示。"""


@dataclass
class ChatResult:
    """统一返回结构，屏蔽各厂商响应格式差异。"""

    content: str
    model: str
    provider: str
    usage: Dict[str, Any] = field(default_factory=dict)


class BaseLLMClient(ABC):
    provider: str = "base"

    @property
    def configured(self) -> bool:
        return True

    @abstractmethod
    def chat(
        self,
        messages: List[Dict[str, str]],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> ChatResult:
        """messages 格式：[{"role": "system|user|assistant", "content": "..."}]"""
        raise NotImplementedError
