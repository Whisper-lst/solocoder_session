from typing import Any, Optional
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    APP_NAME: str = "E2E Messenger - 端到端加密即时通讯"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = True
    
    SECRET_KEY: str = "your-secret-key-change-in-production-please-32bytes"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days
    
    DATABASE_URL: str = "sqlite+aiosqlite:///./e2e_messenger.db"
    
    REDIS_URL: Optional[str] = None
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0
    
    MAX_MESSAGE_SIZE: int = 10 * 1024 * 1024  # 10MB
    MAX_VOICE_MESSAGE_SIZE: int = 50 * 1024 * 1024  # 50MB
    
    E2E_ENCRYPTION_ENABLED: bool = True
    FORWARD_SECRECY_ENABLED: bool = True
    
    MATRIX_HOMESERVER_URL: Optional[str] = None
    MATRIX_ENABLED: bool = False
    
    CORS_ORIGINS: list[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]
    
    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = "ignore"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
