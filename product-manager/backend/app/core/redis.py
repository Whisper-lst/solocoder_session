from collections.abc import AsyncGenerator

import redis.asyncio as redis

from app.core.config import settings


async def get_redis() -> AsyncGenerator[redis.Redis, None]:
    r = redis.from_url(
        settings.REDIS_URL,
        encoding="utf-8",
        decode_responses=False,
    )
    try:
        yield r
    finally:
        await r.aclose()
