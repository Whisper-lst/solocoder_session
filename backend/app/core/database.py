from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from motor.motor_asyncio import AsyncIOMotorClient
import redis.asyncio as redis
from app.core.config import settings

# PostgreSQL 异步引擎
postgres_engine = create_async_engine(
    settings.postgres_url,
    echo=settings.DEBUG,
    future=True
)

# PostgreSQL 会话工厂
AsyncPostgresSession = async_sessionmaker(
    postgres_engine,
    class_=AsyncSession,
    expire_on_commit=False
)

# MongoDB 客户端
mongodb_client = None
mongodb_db = None

# Redis 客户端
redis_client = None

class Base(DeclarativeBase):
    pass

async def init_databases():
    """初始化所有数据库连接"""
    global mongodb_client, mongodb_db, redis_client
    
    # 初始化 MongoDB
    mongodb_client = AsyncIOMotorClient(settings.MONGODB_URL)
    mongodb_db = mongodb_client[settings.MONGODB_DB_NAME]
    
    # 初始化 Redis
    redis_client = redis.from_url(settings.REDIS_URL, encoding="utf-8", decode_responses=True)
    
    # 创建 PostgreSQL 表
    async with postgres_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

async def close_databases():
    """关闭所有数据库连接"""
    global mongodb_client, redis_client
    
    if mongodb_client:
        mongodb_client.close()
    
    if redis_client:
        await redis_client.close()

async def get_postgres_session() -> AsyncSession:
    """获取 PostgreSQL 会话"""
    async with AsyncPostgresSession() as session:
        try:
            yield session
        finally:
            await session.close()

def get_mongodb():
    """获取 MongoDB 数据库实例"""
    return mongodb_db

def get_redis():
    """获取 Redis 客户端"""
    return redis_client
