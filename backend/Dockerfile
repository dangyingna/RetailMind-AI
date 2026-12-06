# RetailMind AI 后端镜像
FROM python:3.10-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    TZ=Asia/Shanghai

WORKDIR /app

# faiss 运行需要 libgomp1；curl 用于容器健康检查
RUN apt-get update \
    && apt-get install -y --no-install-recommends libgomp1 curl tzdata \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt ./
# 默认使用清华源加速；如在其他网络环境可覆盖：
# docker compose build --build-arg PIP_INDEX_URL=https://pypi.org/simple
ARG PIP_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple
RUN pip install --no-cache-dir -i "$PIP_INDEX_URL" -r requirements.txt

COPY . .

RUN mkdir -p /app/data/uploads /app/data/faiss

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=40s --retries=3 \
    CMD curl -fsS http://127.0.0.1:8000/api/health || exit 1

# 2 个 worker 兼顾并发；向量索引会在每个 worker 启动时从数据库重建
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]
