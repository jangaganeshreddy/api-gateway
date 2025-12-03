"""
User Model
Authenticated user information from JWT.
"""

from pydantic import BaseModel
from typing import Optional


class User(BaseModel):
    """Authenticated user from JWT."""
    user_id: str
    email: Optional[str] = None
    scopes: list[str] = []
    
    def has_scope(self, scope: str) -> bool:
        return scope in self.scopes
    
    def has_any_scope(self, scopes: list[str]) -> bool:
        return any(s in self.scopes for s in scopes)