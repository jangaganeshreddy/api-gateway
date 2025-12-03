"""
Rate Limiter Middleware
Redis-based sliding window rate limiting per IP and per user.
"""

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
import redis.asyncio as redis
import logging

logger = logging.getLogger("gateway")


class RateLimiterMiddleware(BaseHTTPMiddleware):
    """Limits requests per IP using Redis sliding window."""
    
    def __init__(self, app, redis_client: redis.Redis, limit: int = 100, window: int = 60):
        super().__init__(app)
        self.redis = redis_client
        self.limit = limit      # requests per window
        self.window = window    # window in seconds
    
    async def dispatch(self, request: Request, call_next):
        # Skip if Redis not available
        if not self.redis:
            return await call_next(request)
        
        client_ip = request.client.host if request.client else "unknown"
        key = f"ratelimit:ip:{client_ip}"
        
        try:
            # Get current count
            current = await self.redis.get(key)
            current_count = int(current) if current else 0
            
            # Check limit
            if current_count >= self.limit:
                ttl = await self.redis.ttl(key)
                logger.warning(f"Rate limit exceeded: {client_ip}")
                return JSONResponse(
                    status_code=429,
                    content={
                        "error": "Too Many Requests",
                        "message": f"Rate limit exceeded. Try again in {ttl} seconds."
                    },
                    headers={
                        "X-RateLimit-Limit": str(self.limit),
                        "X-RateLimit-Remaining": "0",
                        "Retry-After": str(ttl)
                    }
                )
            
            # Increment counter
            pipe = self.redis.pipeline()
            pipe.incr(key)
            pipe.expire(key, self.window)
            await pipe.execute()
            
            # Process request
            response = await call_next(request)
            
            # Add rate limit headers
            response.headers["X-RateLimit-Limit"] = str(self.limit)
            response.headers["X-RateLimit-Remaining"] = str(self.limit - current_count - 1)
            
            return response
            
        except Exception as e:
            logger.error(f"Rate limiter error: {e}")
            return await call_next(request)


class UserRateLimiter:
    """Rate limit per authenticated user (used after auth middleware)."""
    
    def __init__(self, redis_client: redis.Redis, limit: int = 200, window: int = 60):
        self.redis = redis_client
        self.limit = limit
        self.window = window
    
    async def check(self, user_id: str) -> tuple[bool, int]:
        """Returns (allowed, remaining)."""
        if not self.redis:
            return True, self.limit
        
        key = f"ratelimit:user:{user_id}"
        
        try:
            current = await self.redis.get(key)
            current_count = int(current) if current else 0
            
            if current_count >= self.limit:
                return False, 0
            
            pipe = self.redis.pipeline()
            pipe.incr(key)
            pipe.expire(key, self.window)
            await pipe.execute()
            
            return True, self.limit - current_count - 1
            
        except Exception:
            return True, self.limit