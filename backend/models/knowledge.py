"""知识库 / 文档 / 分片三层结构。"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict
from sqlalchemy import (
    BigInteger,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from core.database import Base


class KnowledgeBase(Base):
    """知识库：可以按业务建多个，比如售后政策库、门店 SOP 库。"""

    __tablename__ = "knowledge_base"
    __table_args__ = (
        UniqueConstraint("kb_code", name="uk_knowledge_base_kb_code"),
        Index("idx_knowledge_base_owner_id", "owner_id"),
        Index("idx_knowledge_base_kb_type", "kb_type"),
        {"comment": "知识库表"},
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True, comment="主键")
    kb_code: Mapped[str] = mapped_column(String(64), nullable=False, comment="知识库编码")
    name: Mapped[str] = mapped_column(String(100), nullable=False, comment="知识库名称")
    kb_type: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default="general", comment="after_sale 售后 / store_sop 门店SOP / goods 商品 / general"
    )
    description: Mapped[Optional[str]] = mapped_column(Text, default=None, comment="知识库说明")
    owner_id: Mapped[Optional[int]] = mapped_column(
        BigInteger, ForeignKey("sys_user.id", name="fk_knowledge_base_owner_id"), default=None, comment="负责人"
    )
    status: Mapped[int] = mapped_column(SmallInteger, nullable=False, server_default=text("1"), comment="1 启用 / 0 停用")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )
    deleted: Mapped[int] = mapped_column(SmallInteger, nullable=False, server_default=text("0"), comment="软删除标记")


class KnowledgeDocument(Base):
    """文档表：记录上传的 pdf / word / txt 文件及其解析状态。"""

    __tablename__ = "knowledge_document"
    __table_args__ = (
        Index("idx_knowledge_document_kb_id", "kb_id"),
        Index("idx_knowledge_document_status", "status"),
        Index("idx_knowledge_document_uploader_id", "uploader_id"),
        {"comment": "知识库文档表"},
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True, comment="主键")
    kb_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("knowledge_base.id", name="fk_knowledge_document_kb_id", ondelete="CASCADE"),
        nullable=False,
        comment="所属知识库",
    )
    doc_name: Mapped[str] = mapped_column(String(255), nullable=False, comment="文档名称")
    file_type: Mapped[str] = mapped_column(String(16), nullable=False, server_default="txt", comment="pdf / docx / txt / md")
    file_path: Mapped[Optional[str]] = mapped_column(String(500), default=None, comment="文件存储路径")
    file_size: Mapped[int] = mapped_column(BigInteger, nullable=False, server_default=text("0"), comment="文件大小（字节）")
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default="pending", comment="pending / parsing / indexed / failed"
    )
    chunk_count: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"), comment="分片数量")
    uploader_id: Mapped[Optional[int]] = mapped_column(
        BigInteger, ForeignKey("sys_user.id", name="fk_knowledge_document_uploader_id"), default=None, comment="上传人"
    )
    error_msg: Mapped[Optional[str]] = mapped_column(String(500), default=None, comment="解析失败原因")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )
    deleted: Mapped[int] = mapped_column(SmallInteger, nullable=False, server_default=text("0"), comment="软删除标记")


class KnowledgeChunk(Base):
    """文档分片表：文本块正文 + 在向量库（FAISS）里的编号。"""

    __tablename__ = "knowledge_chunk"
    __table_args__ = (
        UniqueConstraint("doc_id", "chunk_index", name="uk_knowledge_chunk_doc_index"),
        Index("idx_knowledge_chunk_doc_id", "doc_id"),
        Index("idx_knowledge_chunk_kb_id", "kb_id"),
        Index("idx_knowledge_chunk_vector_id", "vector_id"),
        {"comment": "文档分片向量表"},
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True, comment="主键")
    doc_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("knowledge_document.id", name="fk_knowledge_chunk_doc_id", ondelete="CASCADE"),
        nullable=False,
        comment="来源文档",
    )
    kb_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("knowledge_base.id", name="fk_knowledge_chunk_kb_id", ondelete="CASCADE"),
        nullable=False,
        comment="所属知识库（冗余字段，方便按库过滤）",
    )
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"), comment="分片序号")
    content: Mapped[str] = mapped_column(Text, nullable=False, comment="分片文本内容")
    vector_id: Mapped[Optional[int]] = mapped_column(BigInteger, default=None, comment="FAISS 向量编号")
    token_count: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"), comment="分片 token 数")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )
    deleted: Mapped[int] = mapped_column(SmallInteger, nullable=False, server_default=text("0"), comment="软删除标记")


# ---------------- schema ----------------


class KnowledgeBaseCreate(BaseModel):
    kb_code: str
    name: str
    kb_type: str = "general"
    description: Optional[str] = None


class KnowledgeBaseUpdate(BaseModel):
    """编辑知识库：字段都可选，只改传了的。"""

    name: Optional[str] = None
    kb_type: Optional[str] = None
    description: Optional[str] = None
    status: Optional[int] = None


class KnowledgeBaseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    kb_code: str
    name: str
    kb_type: str
    description: Optional[str] = None
    owner_id: Optional[int] = None
    status: int
    doc_count: int = 0
    chunk_count: int = 0
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class KnowledgeDocumentCreate(BaseModel):
    kb_id: int
    doc_name: str
    file_type: str = "txt"
    file_path: Optional[str] = None
    file_size: int = 0


class KnowledgeDocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    kb_id: int
    doc_name: str
    file_type: str
    file_path: Optional[str] = None
    file_size: int
    status: str
    chunk_count: int
    uploader_id: Optional[int] = None
    uploader_name: Optional[str] = None
    error_msg: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class KnowledgeChunkOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    doc_id: int
    kb_id: int
    chunk_index: int
    content: str
    vector_id: Optional[int] = None
    created_at: Optional[datetime] = None
