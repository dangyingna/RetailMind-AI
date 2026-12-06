"""文本向量化工具。

骨架阶段用「本地哈希向量」：不需要联网、不需要下载模型，装上就能跑通整条链路。
后续接真实语义向量模型（如 bge-m3、OpenAI text-embedding）时，
只要新增一个同样实现 embed() 方法的类，并在 get_embedder() 里按配置切换即可。
"""

import hashlib
from typing import List

import numpy as np

from core.config import settings


class LocalHashEmbedder:
    """把文本按字/二元组做哈希散列到固定维度，并做归一化。"""

    def __init__(self, dim: int = 512):
        self.dim = dim

    def embed(self, texts: List[str]) -> np.ndarray:
        vectors = np.zeros((len(texts), self.dim), dtype="float32")
        for row, text in enumerate(texts):
            for token in self._tokenize(text):
                digest = hashlib.md5(token.encode("utf-8")).digest()
                index = int.from_bytes(digest[:4], "little") % self.dim
                sign = 1.0 if digest[4] % 2 == 0 else -1.0
                vectors[row, index] += sign

        norms = np.linalg.norm(vectors, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        return vectors / norms

    @staticmethod
    def _tokenize(text: str, n: int = 2) -> List[str]:
        compact = "".join(text.split())
        if not compact:
            return []
        grams = list(compact)
        grams += [compact[i : i + n] for i in range(len(compact) - n + 1)]
        return grams


class Embedder:
    """对外统一入口，屏蔽具体实现。"""

    def __init__(self, provider: str = "local_hash", dim: int = 512):
        if provider != "local_hash":
            raise ValueError(f"暂不支持的向量化方式：{provider}（当前仅实现 local_hash）")
        self.provider = provider
        self.dim = dim
        self._impl = LocalHashEmbedder(dim=dim)

    def embed(self, texts: List[str]) -> np.ndarray:
        return self._impl.embed(texts)

    def embed_one(self, text: str) -> np.ndarray:
        return self.embed([text])[0]


def get_embedder() -> Embedder:
    return Embedder(provider=settings.EMBEDDING_PROVIDER, dim=settings.EMBEDDING_DIM)
