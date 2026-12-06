"""RetailMind AI 后端入口。

启动方式（在 backend 目录下）：
    uvicorn main:app --reload --port 8000
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.router import api_router
from core.config import settings
from core.database import test_connection
from utils.common import mask_secret, setup_logging

logger = logging.getLogger("retailmind")


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    logger.info("启动 %s v%s（环境：%s）", settings.APP_NAME, settings.APP_VERSION, settings.APP_ENV)

    db_result = test_connection()
    if db_result["connected"]:
        logger.info("MySQL 连接成功，数据库：%s，版本：%s", db_result["database"], db_result["mysql_version"])
        # 启动时从 knowledge_chunk 重建一次向量索引，保证重启后检索可用
        try:
            from core.database import SessionLocal
            from services.rag_service import rag_service

            with SessionLocal() as db:
                chunk_count = rag_service.rebuild(db)
            logger.info("向量索引就绪：%s 条分片", chunk_count)
        except Exception as exc:  # 索引失败不影响服务启动，检索时会再尝试
            logger.warning("向量索引初始化失败：%s", exc)
    else:
        # 骨架阶段不让数据库异常阻断启动，健康检查接口会把原因返回出来
        logger.warning("MySQL 连接失败：%s", db_result["error"])

    logger.info(
        "大模型配置：provider=%s，model=%s，key=%s",
        settings.LLM_PROVIDER,
        settings.LLM_MODEL,
        mask_secret(settings.LLM_API_KEY) or "（未填写）",
    )
    yield
    logger.info("服务已关闭")


app = FastAPI(
    title=f"{settings.APP_NAME} API",
    version=settings.APP_VERSION,
    description="零售智能运营协作平台后端骨架",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix=settings.API_PREFIX)


@app.get("/", tags=["基础"], summary="服务信息")
def root():
    return {"app": settings.APP_NAME, "version": settings.APP_VERSION, "docs": "/docs"}


@app.get("/health", tags=["基础"], summary="健康检查：数据库 + 大模型")
@app.get(f"{settings.API_PREFIX}/health", tags=["基础"], summary="健康检查（前端调用路径）")
def health():
    db_result = test_connection()
    return {
        "status": "ok" if db_result["connected"] else "degraded",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "database": db_result,
        "llm": {
            "provider": settings.LLM_PROVIDER,
            "model": settings.LLM_MODEL,
            "base_url": settings.LLM_BASE_URL,
            "configured": settings.llm_configured,
        },
        "rag": {
            "embedding_provider": settings.EMBEDDING_PROVIDER,
            "embedding_dim": settings.EMBEDDING_DIM,
        },
    }
