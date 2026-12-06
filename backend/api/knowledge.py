"""知识库接口：知识库 CRUD、文档上传/解析/入库、文档与分片查询。

权限说明：
- 查看类接口需要 knowledge:view
- 新建/编辑/删除知识库与文档需要 knowledge:create
- 重新入库（切分+向量化）需要 knowledge:ingest
"""

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from sqlalchemy.orm import Session

from core.database import get_db
from core.deps import require_permission
from models.knowledge import (
    KnowledgeBaseCreate,
    KnowledgeBaseOut,
    KnowledgeBaseUpdate,
    KnowledgeChunkOut,
    KnowledgeDocumentOut,
)
from models.rbac import SysUser
from services import knowledge_service
from utils.document_parser import get_extension

router = APIRouter(prefix="/knowledge", tags=["知识库"])


# ---------------- 知识库 ----------------


@router.get("/bases", response_model=list[KnowledgeBaseOut], summary="知识库列表（带文档数/分片数）")
def list_bases(
    db: Session = Depends(get_db),
    _perm: SysUser = Depends(require_permission("knowledge:view")),
):
    return knowledge_service.list_bases(db)


@router.post("/bases", response_model=KnowledgeBaseOut, summary="新建知识库")
def create_base(
    payload: KnowledgeBaseCreate,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(require_permission("knowledge:create")),
):
    return knowledge_service.create_base(db, payload, owner_id=current_user.id)


@router.get("/bases/{kb_id}", response_model=KnowledgeBaseOut, summary="知识库详情")
def get_base(
    kb_id: int,
    db: Session = Depends(get_db),
    _perm: SysUser = Depends(require_permission("knowledge:view")),
):
    return knowledge_service.get_base(db, kb_id)


@router.put("/bases/{kb_id}", response_model=KnowledgeBaseOut, summary="编辑知识库")
def update_base(
    kb_id: int,
    payload: KnowledgeBaseUpdate,
    db: Session = Depends(get_db),
    _perm: SysUser = Depends(require_permission("knowledge:create")),
):
    return knowledge_service.update_base(db, kb_id, payload)


@router.delete("/bases/{kb_id}", summary="删除知识库（库内还有文档时拒绝）")
def delete_base(
    kb_id: int,
    db: Session = Depends(get_db),
    _perm: SysUser = Depends(require_permission("knowledge:create")),
):
    return knowledge_service.delete_base(db, kb_id)


# ---------------- 文档 ----------------


@router.get("/documents", summary="文档列表（分页，可按知识库/状态/名称过滤）")
def list_documents(
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=100),
    kb_id: int | None = None,
    keyword: str | None = None,
    status: str | None = None,
    db: Session = Depends(get_db),
    _perm: SysUser = Depends(require_permission("knowledge:view")),
):
    return knowledge_service.list_documents(
        db, page=page, size=size, kb_id=kb_id, keyword=keyword, status=status
    )


# 注意：/documents/upload 必须写在 /documents/{doc_id} 前面，否则会被动态路由抢走
@router.post(
    "/documents/upload",
    response_model=KnowledgeDocumentOut,
    summary="上传文档（pdf/docx/txt/md），自动解析、切分、向量入库",
)
async def upload_document(
    kb_id: int = Form(..., description="所属知识库 ID"),
    file: UploadFile = File(..., description="要上传的文档"),
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(require_permission("knowledge:create")),
):
    if not get_extension(file.filename or ""):
        raise HTTPException(status_code=400, detail="文件缺少扩展名")
    content = await file.read()
    return knowledge_service.upload_document(
        db,
        kb_id=kb_id,
        filename=file.filename or "未命名文档",
        content=content,
        uploader_id=current_user.id,
    )


@router.get("/documents/{doc_id}", response_model=KnowledgeDocumentOut, summary="文档详情")
def get_document(
    doc_id: int,
    db: Session = Depends(get_db),
    _perm: SysUser = Depends(require_permission("knowledge:view")),
):
    return knowledge_service.get_document(db, doc_id)


@router.get("/documents/{doc_id}/preview", summary="文档在线预览（返回解析后的纯文本）")
def preview_document(
    doc_id: int,
    db: Session = Depends(get_db),
    _perm: SysUser = Depends(require_permission("knowledge:view")),
):
    return knowledge_service.preview_document(db, doc_id)


@router.delete("/documents/{doc_id}", summary="删除文档（同时删除分片与向量）")
def delete_document(
    doc_id: int,
    db: Session = Depends(get_db),
    _perm: SysUser = Depends(require_permission("knowledge:create")),
):
    return knowledge_service.delete_document(db, doc_id)


@router.post("/documents/{doc_id}/reindex", response_model=KnowledgeDocumentOut, summary="重新切分并向量入库")
def reindex_document(
    doc_id: int,
    db: Session = Depends(get_db),
    _perm: SysUser = Depends(require_permission("knowledge:ingest")),
):
    return knowledge_service.reindex_document(db, doc_id)


@router.get("/documents/{doc_id}/chunks", response_model=list[KnowledgeChunkOut], summary="查看文档分片")
def list_chunks(
    doc_id: int,
    keyword: str | None = None,
    db: Session = Depends(get_db),
    _perm: SysUser = Depends(require_permission("knowledge:view")),
):
    return knowledge_service.list_chunks(db, doc_id, keyword=keyword)
