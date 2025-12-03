"""
Route Model
Pydantic model for route configuration.
"""

from pydantic import BaseModel
from typing import Optional


class Route(BaseModel):
    """Route configuration."""
    path: str
    service: str
    strip_prefix: str = ""
    auth_required: bool = False
    scopes_required: list[str] = []
    rate_limit: str = "100/minute"
    cache_ttl: int = 0
    connect_timeout: float = 5.0
    read_timeout: float = 30.0
    retries: int = 3