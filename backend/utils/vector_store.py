"""FAISS 向量库封装：写入向量、相似度检索、落盘保存。

FAISS 是 Facebook 开源的向量检索引擎，负责「给一段话，快速找出最相近的几条」。
这里做了一层薄封装，业务代码不直接依赖 faiss 的 API。
"""

import os
import pickle
from typing import List, Optional, Tuple

import numpy as np

try:  # faiss 安装失败时不让整个项目起不来
    import faiss

    FAISS_AVAILABLE = True
except ImportError:  # pragma: no cover
    faiss = None
    FAISS_AVAILABLE = False


class FaissVectorStore:
    """基于内积（余弦相似度）的向量集合。"""

    def __init__(self, dim: int, index_path: Optional[str] = None):
        if not FAISS_AVAILABLE:
            raise RuntimeError("未安装 faiss，请先执行 pip install faiss-cpu")
        self.dim = dim
        self.index_path = index_path
        self.index = faiss.IndexFlatIP(dim)  # 向量已归一化，内积即余弦相似度
        self.ids: List[int] = []
        if index_path and os.path.exists(index_path):
            self.load()

    def add(self, vectors: np.ndarray, ids: List[int]) -> None:
        if len(vectors) != len(ids):
            raise ValueError("向量数量与 id 数量必须一致")
        self.index.add(np.ascontiguousarray(vectors, dtype="float32"))
        self.ids.extend(ids)

    def search(self, vector: np.ndarray, top_k: int = 5) -> List[Tuple[int, float]]:
        """返回 [(id, 相似度分数)]，分数越高越相近。"""
        if self.index.ntotal == 0:
            return []
        query = np.ascontiguousarray(vector.reshape(1, -1), dtype="float32")
        scores, positions = self.index.search(query, min(top_k, self.index.ntotal))
        results: List[Tuple[int, float]] = []
        for score, pos in zip(scores[0], positions[0]):
            if pos == -1:
                continue
            results.append((self.ids[pos], float(score)))
        return results

    def save(self) -> None:
        if not self.index_path:
            return
        os.makedirs(os.path.dirname(self.index_path), exist_ok=True)
        faiss.write_index(self.index, self.index_path)
        with open(self.index_path + ".pkl", "wb") as fp:
            pickle.dump(self.ids, fp)

    def load(self) -> None:
        self.index = faiss.read_index(self.index_path)
        with open(self.index_path + ".pkl", "rb") as fp:
            self.ids = pickle.load(fp)

    @property
    def size(self) -> int:
        return int(self.index.ntotal)
