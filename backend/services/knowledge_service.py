"""知识库业务服务：知识库 CRUD、文档上传/解析/入库、文档与分片查询。"""

import os
import uuid

from fastapi import HTTPException
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from core.config import settings
from models.knowledge import (
    KnowledgeBase,
    KnowledgeBaseCreate,
    KnowledgeBaseOut,
    KnowledgeBaseUpdate,
    KnowledgeChunk,
    KnowledgeChunkOut,
    KnowledgeDocument,
    KnowledgeDocumentOut,
)
from models.rbac import SysUser
from services.rag_service import rag_service
from utils.common import page_result
from utils.document_parser import SUPPORTED_EXTENSIONS, get_extension, parse_document


# ---------------- 知识库 ----------------


def _get_base_or_404(db: Session, kb_id: int) -> KnowledgeBase:
    base = db.get(KnowledgeBase, kb_id)
    if base is None or base.deleted == 1:
        raise HTTPException(status_code=404, detail="知识库不存在")
    return base


def _to_base_out(db: Session, base: KnowledgeBase) -> KnowledgeBaseOut:
    out = KnowledgeBaseOut.model_validate(base)
    out.doc_count = int(
        db.query(func.count(KnowledgeDocument.id))
        .filter(KnowledgeDocument.kb_id == base.id, KnowledgeDocument.deleted == 0)
        .scalar()
        or 0
    )
    out.chunk_count = int(
        db.query(func.count(KnowledgeChunk.id))
        .filter(KnowledgeChunk.kb_id == base.id, KnowledgeChunk.deleted == 0)
        .scalar()
        or 0
    )
    return out


def list_bases(db: Session):
    bases = db.query(KnowledgeBase).filter(KnowledgeBase.deleted == 0).order_by(KnowledgeBase.id).all()
    return [_to_base_out(db, base) for base in bases]


def get_base(db: Session, kb_id: int):
    return _to_base_out(db, _get_base_or_404(db, kb_id))


def create_base(db: Session, payload: KnowledgeBaseCreate, owner_id: int):
    if db.query(KnowledgeBase).filter(KnowledgeBase.kb_code == payload.kb_code).first():
        raise HTTPException(status_code=400, detail="该知识库编码已存在")
    base = KnowledgeBase(**payload.model_dump(), owner_id=owner_id)
    db.add(base)
    db.commit()
    db.refresh(base)
    return _to_base_out(db, base)


def update_base(db: Session, kb_id: int, payload: KnowledgeBaseUpdate):
    base = _get_base_or_404(db, kb_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(base, field, value)
    db.commit()
    db.refresh(base)
    return _to_base_out(db, base)


def delete_base(db: Session, kb_id: int):
    base = _get_base_or_404(db, kb_id)
    doc_count = int(
        db.query(func.count(KnowledgeDocument.id))
        .filter(KnowledgeDocument.kb_id == base.id, KnowledgeDocument.deleted == 0)
        .scalar()
        or 0
    )
    if doc_count > 0:
        raise HTTPException(
            status_code=400,
            detail=f"该知识库下还有 {doc_count} 份文档，请先删除文档后再删除知识库",
        )
    base.deleted = 1
    db.commit()
    return {"kb_id": base.id, "message": "知识库已删除"}


# ---------------- 文档 ----------------


def _get_document_or_404(db: Session, doc_id: int) -> KnowledgeDocument:
    doc = db.get(KnowledgeDocument, doc_id)
    if doc is None or doc.deleted == 1:
        raise HTTPException(status_code=404, detail="文档不存在")
    return doc


def _enrich_documents(db: Session, docs: list[KnowledgeDocument]) -> list[KnowledgeDocumentOut]:
    """给文档补上传人姓名，列表里能直接看到是谁传的。"""
    uploader_ids = {doc.uploader_id for doc in docs if doc.uploader_id}
    users = (
        dict(db.query(SysUser.id, SysUser.real_name).filter(SysUser.id.in_(uploader_ids)).all())
        if uploader_ids
        else {}
    )
    items = []
    for doc in docs:
        out = KnowledgeDocumentOut.model_validate(doc)
        out.uploader_name = users.get(doc.uploader_id)
        items.append(out)
    return items


def list_documents(
    db: Session,
    page: int = 1,
    size: int = 10,
    kb_id: int | None = None,
    keyword: str | None = None,
    status: str | None = None,
):
    query = db.query(KnowledgeDocument).filter(KnowledgeDocument.deleted == 0)
    if kb_id:
        query = query.filter(KnowledgeDocument.kb_id == kb_id)
    if keyword:
        query = query.filter(or_(KnowledgeDocument.doc_name.like(f"%{keyword}%")))
    if status:
        query = query.filter(KnowledgeDocument.status == status)
    query = query.order_by(KnowledgeDocument.id.desc())
    total = query.count()
    items = query.offset((page - 1) * size).limit(size).all()
    return page_result(_enrich_documents(db, items), total, page, size)


def get_document(db: Session, doc_id: int):
    doc = _get_document_or_404(db, doc_id)
    return _enrich_documents(db, [doc])[0]


def preview_document(db: Session, doc_id: int, max_chars: int = 20000) -> dict:
    """读取原始文件并解析成文本，供前端在线预览。

    演示数据可能只有分片没有原始文件，这时退化为「用分片拼接预览」。
    """
    doc = _get_document_or_404(db, doc_id)
    if not doc.file_path or not os.path.exists(doc.file_path):
        chunks = (
            db.query(KnowledgeChunk)
            .filter(KnowledgeChunk.doc_id == doc.id, KnowledgeChunk.deleted == 0)
            .order_by(KnowledgeChunk.chunk_index)
            .all()
        )
        if not chunks:
            raise HTTPException(status_code=400, detail="原始文件已丢失，且没有可预览的分片")
        text = "\n\n".join(chunk.content for chunk in chunks)
        return {
            "doc_id": doc.id,
            "doc_name": doc.doc_name,
            "file_type": doc.file_type,
            "content": text[:max_chars],
            "truncated": len(text) > max_chars,
            "source": "chunks",
        }
    with open(doc.file_path, "rb") as fp:
        content = fp.read()
    try:
        text = parse_document(doc.doc_name, content)
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(status_code=400, detail=f"解析失败：{exc}")
    truncated = len(text) > max_chars
    return {
        "doc_id": doc.id,
        "doc_name": doc.doc_name,
        "file_type": doc.file_type,
        "content": text[:max_chars],
        "truncated": truncated,
        "source": "file",
    }


def upload_document(
    db: Session,
    kb_id: int,
    filename: str,
    content: bytes,
    uploader_id: int | None = None,
):
    """上传 → 解析 → 切分 → 向量化入库，一次完成。"""
    base = _get_base_or_404(db, kb_id)

    if not content:
        raise HTTPException(status_code=400, detail="上传的文件是空的")
    ext = get_extension(filename)
    if ext not in SUPPORTED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"不支持的文件类型：{ext or '未知'}，仅支持 pdf / docx / txt / md",
        )
    max_bytes = settings.MAX_UPLOAD_MB * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(status_code=400, detail=f"文件超过大小限制（{settings.MAX_UPLOAD_MB}MB）")

    try:
        text = parse_document(filename, content)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc))

    if not text.strip():
        raise HTTPException(status_code=400, detail="没有从文件中解析出文字，可能是扫描版 PDF 或空文件")

    file_path = _save_upload_file(filename, content)

    doc = KnowledgeDocument(
        kb_id=base.id,
        doc_name=os.path.basename(filename),
        file_type=ext,
        file_path=file_path,
        file_size=len(content),
        status="parsing",
        uploader_id=uploader_id,
    )
    db.add(doc)
    db.flush()

    try:
        chunk_count = rag_service.ingest_document(db, doc, text)
    except RuntimeError as exc:
        db.rollback()
        raise HTTPException(status_code=503, detail=f"向量化失败：{exc}")

    doc.chunk_count = chunk_count
    doc.status = "indexed" if chunk_count else "failed"
    doc.error_msg = None if chunk_count else "文档内容切分后为空，请检查文件内容"
    db.commit()
    db.refresh(doc)
    return KnowledgeDocumentOut.model_validate(doc)


def reindex_document(db: Session, doc_id: int):
    """重新读取原始文件并重建分片/向量，适合改了切分参数或首次入库失败时重试。"""
    doc = _get_document_or_404(db, doc_id)
    if not doc.file_path or not os.path.exists(doc.file_path):
        raise HTTPException(status_code=400, detail="原始文件已丢失，无法重新入库，请重新上传")

    with open(doc.file_path, "rb") as fp:
        content = fp.read()
    try:
        text = parse_document(doc.doc_name, content)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    if not text.strip():
        raise HTTPException(status_code=400, detail="没有从文件中解析出文字")

    try:
        chunk_count = rag_service.ingest_document(db, doc, text)
    except RuntimeError as exc:
        db.rollback()
        raise HTTPException(status_code=503, detail=f"向量化失败：{exc}")

    doc.chunk_count = chunk_count
    doc.status = "indexed" if chunk_count else "failed"
    doc.error_msg = None if chunk_count else "文档内容切分后为空"
    db.commit()
    db.refresh(doc)
    return KnowledgeDocumentOut.model_validate(doc)


def delete_document(db: Session, doc_id: int):
    doc = _get_document_or_404(db, doc_id)
    doc.deleted = 1
    # 分片直接物理删除并重建索引，检索时不会召回已删文档
    rag_service.remove_document(db, doc.id)
    db.commit()
    return {"doc_id": doc.id, "message": "文档已删除"}


def list_chunks(db: Session, doc_id: int, keyword: str | None = None):
    _get_document_or_404(db, doc_id)
    query = db.query(KnowledgeChunk).filter(
        KnowledgeChunk.doc_id == doc_id, KnowledgeChunk.deleted == 0
    )
    if keyword:
        query = query.filter(KnowledgeChunk.content.like(f"%{keyword}%"))
    items = query.order_by(KnowledgeChunk.chunk_index).all()
    return [KnowledgeChunkOut.model_validate(item) for item in items]


def _save_upload_file(filename: str, content: bytes) -> str:
    """把上传文件落盘，返回绝对路径（重新入库时还要用）。"""
    ext = get_extension(filename) or "txt"
    upload_dir = os.path.abspath(settings.UPLOAD_DIR)
    os.makedirs(upload_dir, exist_ok=True)
    target = os.path.join(upload_dir, f"{uuid.uuid4().hex}.{ext}")
    with open(target, "wb") as fp:
        fp.write(content)
    return target
