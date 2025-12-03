"""
Authorization
Checks if user has required permissions (scopes) for a route.
"""

from fastapi import Request
from typing import Optional
import logging

logger = logging.getLogger("gateway")


class Authorization:
    """Checks user permissions against route requirements."""
    
    def check(self, request: Request, required_scopes: list[str]) -> tuple[bool, str]:
        """
        Check if user has required scopes.
        Returns (allowed, error_message).
        """
        # No scopes required
        if not required_scopes:
            return True, ""
        
        # Get user from request state
        user = getattr(request.state, "user", None)
        if not user:
            return False, "User not authenticated"
        
        user_scopes = user.get("scopes", [])
        
        # Check if user has ANY of the required scopes
        if any(scope in user_scopes for scope in required_scopes):
            return True, ""
        
        logger.warning(
            f"Authorization failed: user {user.get('user_id')} "
            f"needs {required_scopes}, has {user_scopes}"
        )
        
        return False, f"Required scopes: {required_scopes}"
    
    def check_all(self, request: Request, required_scopes: list[str]) -> tuple[bool, str]:
        """Check if user has ALL required scopes."""
        if not required_scopes:
            return True, ""
        
        user = getattr(request.state, "user", None)
        if not user:
            return False, "User not authenticated"
        
        user_scopes = set(user.get("scopes", []))
        required = set(required_scopes)
        
        if required.issubset(user_scopes):
            return True, ""
        
        missing = required - user_scopes
        return False, f"Missing scopes: {list(missing)}"
    
    def get_user_id(self, request: Request) -> Optional[str]:
        """Extract user ID from request."""
        user = getattr(request.state, "user", None)
        return user.get("user_id") if user else None