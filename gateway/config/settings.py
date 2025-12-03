"""
GatewayX - Application Settings
Centralized configuration loaded from environment variables.
"""

from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """
    All gateway configuration in one place.
    Values come from environment variables or .env file.
    """
    
    # Application
    app_name: str = "GatewayX"
    debug: bool = False
    
    # Server
    host: str = "0.0.0.0"
    port: int = 8000
    
    # Redis
    redis_host: str = "redis"
    redis_port: int = 6379
    redis_password: Optional[str] = None
    
    # Rate Limiting
    rate_limit_requests: int = 100  # requests per window
    rate_limit_window: int = 60     # window in seconds
    
    # Timeouts (in seconds)
    connect_timeout: float = 5.0
    read_timeout: float = 30.0
    
    # JWT Authentication
    jwt_secret: str = "your-secret-key-change-in-production"
    jwt_algorithm: str = "HS256"
    
    # Circuit Breaker
    circuit_failure_threshold: int = 5   # failures before opening
    circuit_recovery_timeout: int = 30   # seconds before half-open
    
    # Caching
    cache_default_ttl: int = 300  # 5 minutes
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


# Single instance to import everywhere
settings = Settings()