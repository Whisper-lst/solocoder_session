import secrets
from pydantic_settings import BaseSettings
from typing import Optional
from functools import lru_cache

def generate_secret_key() -> str:
    return secrets.token_urlsafe(32)

class Settings(BaseSettings):
    APP_NAME: str = "MonitorHub"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True
    
    DATABASE_URL: str = "sqlite+aiosqlite:///./monitordb.db"
    
    SECRET_KEY: str = generate_secret_key()
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    
    SYNTHETIC_CHECK_INTERVAL: int = 60  # 秒
    
    class Config:
        env_file = ".env"

@lru_cache()
def get_settings() -> Settings:
    return Settings()
