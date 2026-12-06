"""全局配置。

所有可变参数（数据库账号、模型密钥、模型名等）统一从根目录 .env 读取，
代码里不写死任何敏感信息。切换大模型时只需要改 .env 里的 LLM_* 配置。
"""

from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ---------- 应用基础 ----------
    APP_NAME: str = "RetailMind AI"
    APP_VERSION: str = "0.1.0"
    APP_ENV: str = "dev"
    DEBUG: bool = True
    API_PREFIX: str = "/api"
    # 允许跨域访问的前端地址，多个用英文逗号分隔
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    # ---------- MySQL ----------
    DB_HOST: str = "127.0.0.1"
    DB_PORT: int = 3306
    DB_USER: str = "root"
    DB_PASSWORD: str = ""
    DB_NAME: str = "retailmind_ai"
    DB_CHARSET: str = "utf8mb4"
    DB_ECHO: bool = False

    # ---------- JWT（登录凭证） ----------
    JWT_SECRET_KEY: str = "please-change-this-secret-in-env"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 120

    # ---------- 大模型 ----------
    # provider 决定用哪个客户端实现：deepseek / openai / mock
    LLM_PROVIDER: str = "deepseek"
    LLM_API_KEY: str = ""
    LLM_BASE_URL: str = "https://api.deepseek.com/v1"
    LLM_MODEL: str = "deepseek-flash"
    LLM_TEMPERATURE: float = 0.3
    LLM_MAX_TOKENS: int = 1024
    LLM_TIMEOUT: int = 60

    # ---------- RAG / 向量库 ----------
    EMBEDDING_PROVIDER: str = "local_hash"
    EMBEDDING_DIM: int = 512
    FAISS_INDEX_DIR: str = "./data/faiss"
    RAG_TOP_K: int = 5
    CHUNK_SIZE: int = 500
    CHUNK_OVERLAP: int = 50

    # ---------- 文档上传 ----------
    # 上传文件落地目录（相对 backend 目录）
    UPLOAD_DIR: str = "./data/uploads"
    # 单个文件大小上限（MB）
    MAX_UPLOAD_MB: int = 20

    @property
    def cors_origin_list(self) -> List[str]:
        return [item.strip() for item in self.CORS_ORIGINS.split(",") if item.strip()]

    @property
    def database_url(self) -> str:
        """SQLAlchemy 连接串。密码含特殊字符时需要先做 URL 编码。"""
        return (
            f"mysql+pymysql://{self.DB_USER}:{self.DB_PASSWORD}"
            f"@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}?charset={self.DB_CHARSET}"
        )

    @property
    def database_url_masked(self) -> str:
        """打码后的连接串，用于日志和接口返回，避免泄露密码。"""
        return (
            f"mysql+pymysql://{self.DB_USER}:***"
            f"@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}?charset={self.DB_CHARSET}"
        )

    @property
    def llm_configured(self) -> bool:
        """是否具备调用大模型的条件（mock 模式不需要密钥）。"""
        return self.LLM_PROVIDER == "mock" or bool(self.LLM_API_KEY)


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
