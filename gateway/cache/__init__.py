"""
Redis Cache
Caches GET responses to reduce backend load.
"""

import redis.asyncio as redis
import json
import hashlib
import logging

logger = logging.getLogger("gateway")


class RedisCache:
    """Caches HTTP responses in Redis."""
    
    def __init__(self, redis_client: redis.Redis, default_ttl: int = 300):
        self.redis = redis_client
        self.default_ttl = default_ttl  # 5 minutes
    
    def generate_key(self, method: str, path: str, query: str = "", user_id: str = "") -> str:
        """Generate cache key from request details."""
        raw = f"{method}:{path}:{query}:{user_id}"
        return f"cache:{hashlib.md5(raw.encode()).hexdigest()}"
    
    async def get(self, key: str) -> dict | None:
        """Get cached response."""
        if not self.redis:
            return None
        
        try:
            data = await self.redis.get(key)
            if data:
                logger.debug(f"Cache HIT: {key}")
                return json.loads(data)
            logger.debug(f"Cache MISS: {key}")
            return None
        except Exception as e:
            logger.error(f"Cache get error: {e}")
            return None
    
    async def set(self, key: str, response: dict, ttl: int = None):
        """Cache response with TTL."""
        if not self.redis:
            return
        
        try:
            ttl = ttl or self.default_ttl
            await self.redis.setex(key, ttl, json.dumps(response))
            logger.debug(f"Cache SET: {key}, TTL: {ttl}s")
        except Exception as e:
            logger.error(f"Cache set error: {e}")
    
    async def delete(self, key: str):
        """Delete cached entry."""
        if not self.redis:
            return
        
        try:
            await self.redis.delete(key)
        except Exception as e:
            logger.error(f"Cache delete error: {e}")
    
    async def invalidate_pattern(self, pattern: str):
        """Delete all keys matching pattern."""
        if not self.redis:
            return
        
        try:
            keys = await self.redis.keys(f"cache:*{pattern}*")
            if keys:
                await self.redis.delete(*keys)
                logger.info(f"Invalidated {len(keys)} cache entries")
        except Exception as e:
            logger.error(f"Cache invalidate error: {e}")