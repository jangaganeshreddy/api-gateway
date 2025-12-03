"""
Authentication Middleware
Validates JWT tokens and extracts user information.
"""

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
import jwt
import yaml
import logging

logger = logging.getLogger("gateway")


class AuthenticationMiddleware(BaseHTTPMiddleware):
    """Validates JWT tokens for protected routes."""
    
    def __init__(self, app, secret: str, algorithm: str = "HS256", routes_config_path: str = "config/routes.yaml"):
        super().__init__(app)
        self.secret = secret
        self.algorithm = algorithm
        self.load_routes_config(routes_config_path)
    
    def load_routes_config(self, path: str):
        """Load routes to check which need authentication."""
        try:
            with open(path, "r") as f:
                config = yaml.safe_load(f)
                self.routes = config.get("routes", [])
        except FileNotFoundError:
            self.routes = []
    
    def get_route_config(self, path: str) -> dict:
        """Find matching route config for path."""
        for route in self.routes:
            route_path = route["path"].rstrip("/")
            if path.startswith(route_path):
                return route
        return {}
    
    def extract_token(self, request: Request) -> str | None:
        """Extract JWT from Authorization header."""
        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            return auth_header[7:]
        return None
    
    def validate_token(self, token: str) -> dict | None:
        """Validate JWT and return payload."""
        try:
            payload = jwt.decode(token, self.secret, algorithms=[self.algorithm])
            return payload
        except jwt.ExpiredSignatureError:
            logger.warning("Token expired")
            return None
        except jwt.InvalidTokenError as e:
            logger.warning(f"Invalid token: {e}")
            return None
    
    async def dispatch(self, request: Request, call_next):
        # Skip health check
        if request.url.path == "/health":
            return await call_next(request)
        
        # Get route config
        route_config = self.get_route_config(request.url.path)
        
        # Check if auth required
        if not route_config.get("auth_required", False):
            return await call_next(request)
        
        # Extract token
        token = self.extract_token(request)
        if not token:
            return JSONResponse(
                status_code=401,
                content={"error": "Unauthorized", "message": "Missing authentication token"}
            )
        
        # Validate token
        payload = self.validate_token(token)
        if not payload:
            return JSONResponse(
                status_code=401,
                content={"error": "Unauthorized", "message": "Invalid or expired token"}
            )
        
        # Check scopes
        required_scopes = route_config.get("scopes_required", [])
        user_scopes = payload.get("scopes", [])
        
        if required_scopes:
            if not any(scope in user_scopes for scope in required_scopes):
                return JSONResponse(
                    status_code=403,
                    content={
                        "error": "Forbidden",
                        "message": f"Required scopes: {required_scopes}"
                    }
                )
        
        # Attach user info to request
        request.state.user = {
            "user_id": payload.get("sub"),
            "email": payload.get("email"),
            "scopes": user_scopes
        }
        
        return await call_next(request)