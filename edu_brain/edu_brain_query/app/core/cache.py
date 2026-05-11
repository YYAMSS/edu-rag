import redis.asyncio as aioredis
from app.config import settings


class CacheManager:
    """Async Redis cache manager for session and query caching."""

    def __init__(self, redis_url: str | None = None):
        self._redis_url = redis_url or settings.REDIS_URL
        self._redis: aioredis.Redis | None = None

    async def _get_redis(self) -> aioredis.Redis:
        """Lazily initialize and return the Redis connection."""
        if self._redis is None:
            self._redis = aioredis.from_url(self._redis_url, decode_responses=True)
        return self._redis

    async def get(self, key: str) -> str | None:
        """Retrieve a value from cache by key. Returns None if key doesn't exist."""
        r = await self._get_redis()
        return await r.get(key)

    async def set(self, key: str, value: str, ttl: int) -> None:
        """Set a key-value pair in cache with expiration time in seconds."""
        r = await self._get_redis()
        await r.set(key, value, ex=ttl)

    async def delete(self, key: str) -> None:
        """Remove a key from cache."""
        r = await self._get_redis()
        await r.delete(key)

    async def close(self) -> None:
        """Close the Redis connection."""
        if self._redis is not None:
            await self._redis.close()
            self._redis = None
