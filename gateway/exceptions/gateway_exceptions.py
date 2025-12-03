"""
Gateway Exceptions
Custom exceptions with HTTP status codes.
"""

from fastapi import Request
from fastapi.responses import JSONResponse


class GatewayException(Exception):
    """Base gateway exception."""
    status_code = 500
    error = "Internal Server Error"
    
    def __init__(self, message: str = ""):
        self.message = message


class RateLimitExceeded(GatewayException):
    status_code = 429
    error = "Too Many Requests"


class CircuitBreakerOpen(GatewayException):
    status_code = 503
    error = "Service Unavailable"


class ServiceUnavailable(GatewayException):
    status_code = 503
    error = "Service Unavailable"


class GatewayTimeout(GatewayException):
    status_code = 504
    error = "Gateway Timeout"


class AuthenticationFailed(GatewayException):
    status_code = 401
    error = "Unauthorized"


class AuthorizationFailed(GatewayException):
    status_code = 403
    error = "Forbidden"


class RouteNotFound(GatewayException):
    status_code = 404
    error = "Not Found"


async def gateway_exception_handler(request: Request, exc: GatewayException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": exc.error, "message": exc.message}
    )