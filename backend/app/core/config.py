"""应用配置模块"""
from pydantic_settings import BaseSettings
from functools import lru_cache
from typing import Optional


class Settings(BaseSettings):
    """应用设置"""
    # 应用基础配置
    APP_NAME: str = "AIWrite"
    DEBUG: bool = False
    SECRET_KEY: str = "your-secret-key-change-in-production"
    
    # 数据库配置
    DATABASE_URL: str = "postgresql+asyncpg://postgres:123123@localhost:5432/aiwrite"
    
    # Redis配置
    REDIS_URL: str = "redis://localhost:6379/0"
    
    # Celery配置
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"
    
    # LLM配置
    LLM_BASE_URL: str = "https://ark.cn-beijing.volces.com/api/v3"
    LLM_API_KEY: str = ""
    LLM_THINKING_MODEL: str = "ep-20250416105339-bn5l2"  # doubao-seed-1-6-250615
    LLM_WRITING_MODEL: str = "ep-20250416111336-5gnzg"   # deepseek-v3-1-terminus
    LLM_TIMEOUT: int = 120
    LLM_MAX_RETRIES: int = 3
    
    # 文件存储配置
    UPLOAD_DIR: str = "./uploads"
    OUTPUT_DIR: str = "./outputs"
    
    # CORS配置
    CORS_ORIGINS: list[str] = ["http://localhost:5173", "http://localhost:3000"]
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    """获取配置单例"""
    return Settings()


settings = get_settings()
