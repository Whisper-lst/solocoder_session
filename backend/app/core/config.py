from pydantic_settings import BaseSettings
from pydantic import Field
from typing import Optional
import secrets
import string
import os
import sys
import warnings


def generate_secret_key(length: int = 64) -> str:
    """生成安全的随机密钥"""
    alphabet = string.ascii_letters + string.digits + "!@#$%^&*()_-+=[]{}|;:,.<>?"
    return ''.join(secrets.choice(alphabet) for _ in range(length))


def check_security_warnings(settings: 'Settings'):
    """检查安全配置并发出警告"""
    warnings_found = []
    
    # 检查 SECRET_KEY
    default_keys = [
        "your-secret-key-change-in-production",
        "secret",
        "default_secret",
        "changeme",
        "password"
    ]
    
    if settings.SECRET_KEY in default_keys:
        warnings_found.append(
            "⚠️ SECURITY WARNING: Using default SECRET_KEY! "
            "Please set a secure SECRET_KEY in production environment."
        )
    
    # 检查 DEBUG 模式
    if settings.DEBUG:
        warnings_found.append(
            "⚠️ SECURITY WARNING: DEBUG mode is enabled! "
            "This should be disabled in production environment."
        )
    
    # 检查默认数据库密码
    default_passwords = ["postgres", "password", "root", "", "admin"]
    
    if settings.POSTGRES_PASSWORD in default_passwords:
        warnings_found.append(
            "⚠️ SECURITY WARNING: Using default PostgreSQL password! "
            "Please set a secure password in production environment."
        )
    
    # 检查 MongoDB URL 是否包含默认密码
    if "mongodb://" in settings.MONGODB_URL:
        if "@" in settings.MONGODB_URL:
            auth_part = settings.MONGODB_URL.split("@")[0]
            if ":" in auth_part:
                password = auth_part.split(":")[-1]
                if password in default_passwords or password == "":
                    warnings_found.append(
                        "⚠️ SECURITY WARNING: Using default or empty MongoDB password!"
                    )
    
    # 输出警告
    for warning in warnings_found:
        warnings.warn(warning, category=UserWarning)
        print(warning, file=sys.stderr)
    
    return warnings_found


class Settings(BaseSettings):
    # 应用配置
    APP_NAME: str = "全栈可观测性平台"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True
    
    # JWT 配置 - 使用随机密钥作为默认值
    SECRET_KEY: str = Field(default_factory=generate_secret_key)
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # PostgreSQL 配置（用于关系型数据）
    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: str = ""
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_DB: str = "observability"
    
    # MongoDB 配置（用于日志和追踪数据）
    MONGODB_URL: str = "mongodb://localhost:27017"
    MONGODB_DB_NAME: str = "observability"
    
    # Redis 配置（用于缓存和实时数据）
    REDIS_URL: str = "redis://localhost:6379/0"
    REDIS_PASSWORD: Optional[str] = None
    
    # 跨域配置
    CORS_ORIGINS: list = ["http://localhost:3000", "http://localhost:8080"]
    
    # 环境标识
    ENVIRONMENT: str = "development"
    
    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = "ignore"
    
    @property
    def postgres_url(self) -> str:
        """构建 PostgreSQL 异步连接 URL"""
        if self.POSTGRES_PASSWORD:
            return (
                f"postgresql+asyncpg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
                f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
            )
        return (
            f"postgresql+asyncpg://{self.POSTGRES_USER}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )
    
    @property
    def postgres_url_sync(self) -> str:
        """构建 PostgreSQL 同步连接 URL"""
        if self.POSTGRES_PASSWORD:
            return (
                f"postgresql://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
                f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
            )
        return (
            f"postgresql://{self.POSTGRES_USER}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )
    
    @property
    def mongodb_url_with_auth(self) -> str:
        """构建带认证的 MongoDB URL"""
        return self.MONGODB_URL
    
    @property
    def is_production(self) -> bool:
        """检查是否为生产环境"""
        return self.ENVIRONMENT.lower() in ["production", "prod", "prd"]
    
    @property
    def is_development(self) -> bool:
        """检查是否为开发环境"""
        return self.ENVIRONMENT.lower() in ["development", "dev", "local"]
    
    def validate(self) -> 'Settings':
        """验证配置并执行安全检查"""
        # 生产环境必须的配置检查
        if self.is_production:
            # 生产环境必须设置密码
            if not self.POSTGRES_PASSWORD:
                raise ValueError(
                    "POSTGRES_PASSWORD must be set in production environment!"
                )
            
            # 生产环境必须禁用 DEBUG
            if self.DEBUG:
                raise ValueError(
                    "DEBUG must be False in production environment!"
                )
        
        # 执行安全警告检查
        check_security_warnings(self)
        
        return self


# 创建设置实例并验证
settings = Settings().validate()
