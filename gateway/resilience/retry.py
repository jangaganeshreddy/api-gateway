"""
Retry
Automatic retry with exponential backoff for transient failures.
"""

import asyncio
import logging
from typing import Callable, Any

logger = logging.getLogger("gateway")

# Status codes worth retrying
RETRYABLE_STATUS_CODES = {502, 503, 504}


class Retry:
    """Retry failed requests with exponential backoff."""
    
    def __init__(self, max_retries: int = 3, base_delay: float = 0.1, max_delay: float = 2.0):
        self.max_retries = max_retries
        self.base_delay = base_delay  # 100ms
        self.max_delay = max_delay    # 2 seconds
    
    def calculate_delay(self, attempt: int) -> float:
        """Exponential backoff: 0.1s, 0.2s, 0.4s, 0.8s..."""
        delay = self.base_delay * (2 ** attempt)
        return min(delay, self.max_delay)
    
    def should_retry(self, status_code: int) -> bool:
        """Check if status code is retryable."""
        return status_code in RETRYABLE_STATUS_CODES
    
    async def execute(self, func: Callable, *args, **kwargs) -> Any:
        """Execute function with retries."""
        last_exception = None
        
        for attempt in range(self.max_retries + 1):
            try:
                result = await func(*args, **kwargs)
                
                # Check if response status is retryable
                if hasattr(result, "status_code"):
                    if self.should_retry(result.status_code) and attempt < self.max_retries:
                        delay = self.calculate_delay(attempt)
                        logger.warning(f"Retry {attempt + 1}/{self.max_retries}: status {result.status_code}, waiting {delay}s")
                        await asyncio.sleep(delay)
                        continue
                
                return result
                
            except Exception as e:
                last_exception = e
                
                if attempt < self.max_retries:
                    delay = self.calculate_delay(attempt)
                    logger.warning(f"Retry {attempt + 1}/{self.max_retries}: {e}, waiting {delay}s")
                    await asyncio.sleep(delay)
                else:
                    logger.error(f"All retries failed: {e}")
                    raise
        
        if last_exception:
            raise last_exception