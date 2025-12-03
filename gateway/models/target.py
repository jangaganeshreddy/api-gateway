"""
Target Model
Backend service instance.
"""

from pydantic import BaseModel


class Target(BaseModel):
    """Backend service instance."""
    host: str
    port: int
    weight: int = 1
    healthy: bool = True
    
    @property
    def url(self) -> str:
        return f"http://{self.host}:{self.port}"