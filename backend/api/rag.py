"""RAG 接口：文档重新入库、相似检索、基于知识库的问答（含调用日志）、问答历史。"""

import time
import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from core.config import settings
from core.database import get_db
from core.deps import require_permission
from models.ai_log import AiCallLog
from models.chat import ChatHistory
from models.rbac import SysUser
from services import knowledge_service
from services.llm import LLMNotConfiguredError, get_llm_client
from services.rag_service import rag_service
from utils.common import page_result

router = APIRouter(prefix="/rag", tags=["RAG 知识库"])

SYSTEM_PROMPT = "你是零售企业内部的运营助手，回答要简洁、可执行。若参考资料不足，请明确说明。"


class IngestRequest(BaseModel):
    doc_id: int
    text: Optional[str] = None
    kb_id: Optional[int] = None


class SearchRequest(BaseModel):
    query: str
    top_k: Optional[int] = None
    kb_id: Optional[int] = None


class ChatRequest(BaseModel):
    question: str
    kb_id: Optional[int] = None
    session_id: Optional[str] = None
    top_k: Optional[int] = None


class SessionRenameRequest(BaseModel):
    title: str


@router.post("/ingest", summary="重新入库：传 text 则按文本切分，否则重新读取原文件")
def ingest(
    payload: IngestRequest,
    db: Session = Depends(get_db),
    _perm: SysUser = Depends(require_permission("knowledge:ingest")),
):
    if payload.text is not None:
        from models.knowledge import KnowledgeDocument

        doc = db.get(KnowledgeDocument, payload.doc_id)
        if doc is None or doc.deleted == 1:
            raise HTTPException(status_code=404, detail="文档不存在")
        if not payload.text.strip():
            raise HTTPException(status_code=400, detail="文本内容不能为空")
        chunk_count = rag_service.ingest_document(db, doc, payload.text)
        doc.chunk_count = chunk_count
        doc.status = "indexed" if chunk_count else "failed"
        doc.error_msg = None if chunk_count else "文档内容切分后为空"
        db.commit()
        return {"doc_id": doc.id, "chunk_count": chunk_count}

    result = knowledge_service.reindex_document(db, payload.doc_id)
    return {"doc_id": result.id, "chunk_count": result.chunk_count}


@router.post("/search", summary="相似片段检索（返回片段内容、来源文档、相似度）")
def search(
    payload: SearchRequest,
    db: Session = Depends(get_db),
    _perm: SysUser = Depends(require_permission("rag:view")),
) -> List[dict]:
    try:
        return rag_service.search(db, payload.query, top_k=payload.top_k, kb_id=payload.kb_id)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc))


@router.post("/chat", summary="RAG 问答：检索 + 大模型回答 + 记录对话与用量")
def chat(
    payload: ChatRequest,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(require_permission("rag:chat")),
):
    if not payload.question.strip():
        raise HTTPException(status_code=400, detail="问题不能为空")

    client = get_llm_client()
    if not client.configured:
        raise HTTPException(status_code=503, detail="未配置大模型 API Key，请在 .env 中填写 LLM_API_KEY")

    session_id = payload.session_id or uuid.uuid4().hex
    existing_session_count = int(
        db.query(func.count(ChatHistory.id))
        .filter(
            ChatHistory.user_id == current_user.id,
            ChatHistory.session_id == session_id,
            ChatHistory.deleted == 0,
        )
        .scalar()
        or 0
    )

    try:
        contexts = rag_service.search(db, payload.question, top_k=payload.top_k, kb_id=payload.kb_id)
    except RuntimeError:
        contexts = []

    reference = "\n\n".join(
        f"[{i + 1}]（来源：{c['doc_name']}）{c['content']}" for i, c in enumerate(contexts)
    )

    # 同一次会话的前几轮问答带进上下文，回答能接着上文
    history_rows = (
        db.query(ChatHistory)
        .filter(
            ChatHistory.user_id == current_user.id,
            ChatHistory.session_id == session_id,
            ChatHistory.deleted == 0,
        )
        .order_by(ChatHistory.id.desc())
        .limit(3)
        .all()
    )
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    for row in reversed(history_rows):
        messages.append({"role": "user", "content": row.question})
        if row.answer:
            messages.append({"role": "assistant", "content": row.answer})
    messages.append(
        {
            "role": "user",
            "content": f"参考资料：\n{reference or '（无）'}\n\n问题：{payload.question}",
        }
    )

    request_id = uuid.uuid4().hex
    started = time.perf_counter()
    try:
        result = client.chat(messages)
    except LLMNotConfiguredError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except Exception as exc:  # 模型侧报错也要留痕，方便排查
        db.add(
            AiCallLog(
                request_id=request_id,
                user_id=current_user.id,
                scene="rag",
                provider=settings.LLM_PROVIDER,
                model_name=settings.LLM_MODEL,
                latency_ms=int((time.perf_counter() - started) * 1000),
                success=0,
                error_msg=str(exc)[:500],
            )
        )
        db.commit()
        raise HTTPException(status_code=502, detail=f"模型调用失败：{exc}")

    latency_ms = int((time.perf_counter() - started) * 1000)
    usage = result.usage or {}
    prompt_tokens = int(usage.get("prompt_tokens", 0) or 0)
    completion_tokens = int(usage.get("completion_tokens", 0) or 0)
    total_tokens = int(usage.get("total_tokens", 0) or 0)

    db.add(
        AiCallLog(
            request_id=request_id,
            user_id=current_user.id,
            scene="rag",
            provider=result.provider,
            model_name=result.model,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
            latency_ms=latency_ms,
            success=1,
        )
    )
    db.add(
        ChatHistory(
            session_id=session_id,
            session_title=payload.question.strip()[:60] if existing_session_count == 0 else None,
            user_id=current_user.id,
            kb_id=payload.kb_id,
            question=payload.question,
            answer=result.content,
            reference_json=contexts,
            model_name=result.model,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
            latency_ms=latency_ms,
        )
    )
    db.commit()

    return {
        "answer": result.content,
        "model": result.model,
        "provider": result.provider,
        "usage": usage,
        "latency_ms": latency_ms,
        "references": contexts,
        "request_id": request_id,
        "session_id": session_id,
    }


@router.get("/history", summary="问答历史（分页，可按会话/知识库/关键字过滤）")
def history(
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=100),
    session_id: str | None = None,
    kb_id: int | None = None,
    keyword: str | None = None,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(require_permission("rag:view")),
):
    query = db.query(ChatHistory).filter(
        ChatHistory.user_id == current_user.id, ChatHistory.deleted == 0
    )
    if session_id:
        query = query.filter(ChatHistory.session_id == session_id)
    if kb_id:
        query = query.filter(ChatHistory.kb_id == kb_id)
    if keyword:
        like = f"%{keyword}%"
        query = query.filter(or_(ChatHistory.question.like(like), ChatHistory.answer.like(like)))
    query = query.order_by(ChatHistory.id.desc())
    total = query.count()
    rows = query.offset((page - 1) * size).limit(size).all()

    items = [
        {
            "id": row.id,
            "session_id": row.session_id,
            "session_title": row.session_title,
            "kb_id": row.kb_id,
            "question": row.question,
            "answer": row.answer,
            "references": row.reference_json or [],
            "model_name": row.model_name,
            "prompt_tokens": row.prompt_tokens,
            "completion_tokens": row.completion_tokens,
            "total_tokens": row.total_tokens,
            "latency_ms": row.latency_ms,
            "created_at": row.created_at,
        }
        for row in rows
    ]
    return page_result(items, total, page, size)


# ---------------- 会话管理 ----------------


@router.get("/sessions", summary="我的会话列表（按最近提问倒序，含标题与消息数）")
def list_sessions(
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(require_permission("rag:view")),
):
    rows = (
        db.query(ChatHistory)
        .filter(ChatHistory.user_id == current_user.id, ChatHistory.deleted == 0)
        .order_by(ChatHistory.id.desc())
        .all()
    )
    grouped: dict[str, dict] = {}
    for row in rows:
        item = grouped.get(row.session_id)
        if item is None:
            grouped[row.session_id] = {
                "session_id": row.session_id,
                "title": row.session_title or row.question,
                "last_question": row.question,
                "last_time": row.created_at,
                "message_count": 1,
                "kb_id": row.kb_id,
                "model_name": row.model_name,
            }
        else:
            item["message_count"] += 1
            # 倒序遍历，最后覆盖到的一定是这个会话最早的标题
            item["title"] = row.session_title or row.question
            item["kb_id"] = item["kb_id"] or row.kb_id
    return {"items": list(grouped.values())[:limit], "total": len(grouped)}


@router.patch("/sessions/{session_id}", summary="重命名会话")
def rename_session(
    session_id: str,
    payload: SessionRenameRequest,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(require_permission("rag:view")),
):
    title = payload.title.strip()
    if not title:
        raise HTTPException(status_code=400, detail="会话标题不能为空")
    count = (
        db.query(ChatHistory)
        .filter(
            ChatHistory.session_id == session_id,
            ChatHistory.user_id == current_user.id,
            ChatHistory.deleted == 0,
        )
        .update({ChatHistory.session_title: title[:60]}, synchronize_session=False)
    )
    if not count:
        raise HTTPException(status_code=404, detail="会话不存在")
    db.commit()
    return {"session_id": session_id, "title": title[:60], "updated": count}


@router.delete("/sessions/{session_id}", summary="删除会话（软删除该会话全部问答）")
def delete_session(
    session_id: str,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(require_permission("rag:view")),
):
    count = (
        db.query(ChatHistory)
        .filter(
            ChatHistory.session_id == session_id,
            ChatHistory.user_id == current_user.id,
            ChatHistory.deleted == 0,
        )
        .update({ChatHistory.deleted: 1}, synchronize_session=False)
    )
    if not count:
        raise HTTPException(status_code=404, detail="会话不存在")
    db.commit()
    return {"session_id": session_id, "deleted": count}
