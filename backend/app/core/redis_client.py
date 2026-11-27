import redis.asyncio as redis
from app.core.config import settings

redis_client = (
    redis.from_url(settings.redis_url, decode_responses=True, max_connections=50)
    if settings.redis_url
    else None
)

async def get_redis():
    return redis_client
