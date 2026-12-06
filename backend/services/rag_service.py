"""RAG 服务：文本切分 → 向量化 → 写入 FAISS → 相似检索。

设计要点：
- 向量库是「派生数据」，事实来源始终是 MySQL 的 knowledge_chunk 表；
- 服务会在需要时从数据库重建索引，所以后端重启不会丢向量；
- 重新入库 / 删除文档后主动 rebuild，保证检索结果和数据库一致。
"""

import threading
from typing import Dict, List, Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from core.config import settings
from models.knowledge import KnowledgeChunk, KnowledgeDocument
from utils.embedding import get_embedder
from utils.text_splitter import split_text
from utils.vector_store import FAISS_AVAILABLE, FaissVectorStore


class RagService:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._store: Optional[FaissVectorStore] = None
        # 当前索引里有多少条分片，用来判断是否需要重建
        self._indexed_count = 0

    @property
    def available(self) -> bool:
        return FAISS_AVAILABLE

    def _ensure_store(self) -> FaissVectorStore:
        if not FAISS_AVAILABLE:
            raise RuntimeError("未安装 faiss，请先执行 pip install faiss-cpu")
        if self._store is None:
            self._store = FaissVectorStore(dim=settings.EMBEDDING_DIM)
        return self._store

    def _count_chunks(self, db: Session) -> int:
        return int(
            db.query(func.count(KnowledgeChunk.id)).filter(KnowledgeChunk.deleted == 0).scalar() or 0
        )

    def rebuild(self, db: Session) -> int:
        """从 knowledge_chunk 全量重建向量索引，返回重建后的分片数。"""
        rows = (
            db.query(KnowledgeChunk)
            .filter(KnowledgeChunk.deleted == 0)
            .order_by(KnowledgeChunk.id)
            .all()
        )
        with self._lock:
            store = FaissVectorStore(dim=settings.EMBEDDING_DIM)
            if rows:
                vectors = get_embedder().embed([row.content for row in rows])
                # 用数据库主键当向量编号，检索回来就能直接查库
                store.add(vectors, [row.id for row in rows])
            self._store = store
            self._indexed_count = len(rows)
        return len(rows)

    def ensure_ready(self, db: Session) -> None:
        """索引没建、或分片数量对不上时自动重建。"""
        current = self._count_chunks(db)
        if self._store is None or current != self._indexed_count:
            self.rebuild(db)

    def ingest_document(self, db: Session, doc: KnowledgeDocument, text: str) -> int:
        """切分文档并写入分片表 + 向量索引，返回分片数。

        只 flush 不 commit，由调用方统一提交/回滚。
        """
        chunks = split_text(
            text,
            chunk_size=settings.CHUNK_SIZE,
            chunk_overlap=settings.CHUNK_OVERLAP,
        )

        # 重新入库前先清掉旧分片，避免 (doc_id, chunk_index) 唯一约束冲突
        db.query(KnowledgeChunk).filter(KnowledgeChunk.doc_id == doc.id).delete(synchronize_session=False)
        if not chunks:
            db.flush()
            self.rebuild(db)
            return 0

        rows = [
            KnowledgeChunk(
                doc_id=doc.id,
                kb_id=doc.kb_id,
                chunk_index=index,
                content=content,
                token_count=max(1, len(content) // 2),
            )
            for index, content in enumerate(chunks)
        ]
        db.add_all(rows)
        db.flush()  # 先拿到自增 ID
        for row in rows:
            row.vector_id = row.id
        db.flush()

        self.rebuild(db)
        return len(chunks)

    def remove_document(self, db: Session, doc_id: int) -> None:
        """删除某文档的全部分片，并重建索引。"""
        db.query(KnowledgeChunk).filter(KnowledgeChunk.doc_id == doc_id).delete(synchronize_session=False)
        db.flush()
        self.rebuild(db)

    def search(
        self,
        db: Session,
        query: str,
        top_k: Optional[int] = None,
        kb_id: Optional[int] = None,
    ) -> List[Dict]:
        """按语义相似度召回片段；传 kb_id 时只返回该知识库下的内容。"""
        if not query.strip():
            return []
        self.ensure_ready(db)

        limit = top_k or settings.RAG_TOP_K
        # 按知识库过滤时要多取一些候选，过滤后还能凑够 limit 条
        fetch = limit * 3 if kb_id else limit

        with self._lock:
            store = self._ensure_store()
            if store.size == 0:
                return []
            vector = get_embedder().embed_one(query)
            hits = store.search(vector, top_k=fetch)

        if not hits:
            return []

        ids = [chunk_id for chunk_id, _ in hits]
        rows = (
            db.query(KnowledgeChunk)
            .filter(KnowledgeChunk.id.in_(ids), KnowledgeChunk.deleted == 0)
            .all()
        )
        chunk_map = {row.id: row for row in rows}
        doc_ids = {row.doc_id for row in rows}
        doc_names = (
            dict(
                db.query(KnowledgeDocument.id, KnowledgeDocument.doc_name)
                .filter(KnowledgeDocument.id.in_(doc_ids))
                .all()
            )
            if doc_ids
            else {}
        )

        results: List[Dict] = []
        for chunk_id, score in hits:
            row = chunk_map.get(chunk_id)
            if row is None:
                continue
            if kb_id and row.kb_id != kb_id:
                continue
            results.append(
                {
                    "chunk_id": row.id,
                    "doc_id": row.doc_id,
                    "kb_id": row.kb_id,
                    "doc_name": doc_names.get(row.doc_id, ""),
                    "content": row.content,
                    "score": round(score, 4),
                }
            )
            if len(results) >= limit:
                break
        return results


rag_service = RagService()
