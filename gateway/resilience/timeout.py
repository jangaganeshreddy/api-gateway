"""
Timeout
Handles request timeouts with configurable limits.
"""

import asyncio
from typing import Callable, Any
import logging

logger = logging.getLogger("gateway")


class TimeoutError(Exception):
    """Raised when request exceeds timeout."""
    pass


class Timeout:
    """Wraps async calls with timeout."""
    
    def __init__(self, connect_timeout: float = 5.0, read_timeout: float = 30.0):
        self.connect_timeout = connect_timeout
        self.read_timeout = read_timeout
    
    async def execute(self, func: Callable, timeout: float = None, *args, **kwargs) -> Any:
        """Execute function with timeout."""
        timeout = timeout or self.read_timeout
        
        try:
            return await asyncio.wait_for(
                func(*args, **kwargs),
                timeout=timeout
            )
        except asyncio.TimeoutError:
            logger.error(f"Request timeout after {timeout}s")
            raise TimeoutError(f"Request timed out after {timeout} seconds")
    
    def get_timeout_for_route(self, route_config: dict) -> float:
        """Get timeout from route config or use default."""
        return route_config.get("read_timeout", self.read_timeout)