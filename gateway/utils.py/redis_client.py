"""
Redis Client
Connection management with pooling and reconnection.
"""

import redis.asyncio as redis
import logging

logger = logging.getLogger("gateway")


class RedisClient:
    """Manages Redis connection."""
    
    def __init__(self, host: str = "redis", port: int = 6379, password: str = None):
        self.host = host
        self.port = port
        self.password = password
        self.client: redis.Redis = None
    
    async def connect(self) -> redis.Redis:
        """Connect to Redis."""
        try:
            self.client = redis.Redis(
                host=self.host,
                port=self.port,
                password=self.password,
                decode_responses=True
            )
            await self.client.ping()
            logger.info(f"Connected to Redis at {self.host}:{self.port}")
            return self.client
        except Exception as e:
            logger.error(f"Redis connection failed: {e}")
            return None
    
    async def disconnect(self):
        """Close Redis connection."""
        if self.client:
            await self.client.close()
            logger.info("Redis connection closed")
    
    async def health_check(self) -> bool:
        """Check if Redis is healthy."""
        try:
            if self.client:
                await self.client.ping()
                return True
        except Exception:
            pass
        return False