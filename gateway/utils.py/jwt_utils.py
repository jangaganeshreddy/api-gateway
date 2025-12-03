"""
JWT Utils
Token generation and validation.
"""

import jwt
from datetime import datetime, timedelta
from typing import Optional


class JWTUtils:
    """JWT token operations."""
    
    def __init__(self, secret: str, algorithm: str = "HS256"):
        self.secret = secret
        self.algorithm = algorithm
    
    def create_token(self, user_id: str, email: str = "", scopes: list = None, expires_in: int = 3600) -> str:
        """Create JWT token."""
        payload = {
            "sub": user_id,
            "email": email,
            "scopes": scopes or [],
            "iat": datetime.utcnow(),
            "exp": datetime.utcnow() + timedelta(seconds=expires_in)
        }
        return jwt.encode(payload, self.secret, algorithm=self.algorithm)
    
    def validate_token(self, token: str) -> Optional[dict]:
        """Validate and decode token."""
        try:
            return jwt.decode(token, self.secret, algorithms=[self.algorithm])
        except jwt.ExpiredSignatureError:
            return None
        except jwt.InvalidTokenError:
            return None
    
    def get_user_id(self, token: str) -> Optional[str]:
        """Extract user_id from token."""
        payload = self.validate_token(token)
        return payload.get("sub") if payload else None