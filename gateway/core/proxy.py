"""
Proxy
Forwards requests to backend services and returns responses.
"""

from fastapi import Request, Response
from fastapi.responses import JSONResponse
import httpx
import logging

logger = logging.getLogger("gateway")

# Headers that should not be forwarded
HOP_BY_HOP_HEADERS = {
    "connection", "keep-alive", "proxy-authenticate", "proxy-authorization",
    "te", "trailers", "transfer-encoding", "upgrade", "host"
}


class Proxy:
    """Forwards HTTP requests to backend services."""
    
    def __init__(self, connect_timeout: float = 5.0, read_timeout: float = 30.0):
        self.timeout = httpx.Timeout(connect=connect_timeout, read=read_timeout)
        self.client: httpx.AsyncClient = None
    
    async def start(self):
        """Initialize HTTP client."""
        self.client = httpx.AsyncClient(timeout=self.timeout)
    
    async def stop(self):
        """Close HTTP client."""
        if self.client:
            await self.client.aclose()
    
    def filter_headers(self, headers: dict) -> dict:
        """Remove hop-by-hop headers."""
        return {
            k: v for k, v in headers.items()
            if k.lower() not in HOP_BY_HOP_HEADERS
        }
    
    async def forward(
        self,
        request: Request,
        target_url: str,
        path: str,
        request_id: str = ""
    ) -> Response:
        """Forward request to backend and return response."""
        
        # Build full URL
        full_url = f"{target_url}{path}"
        if request.url.query:
            full_url += f"?{request.url.query}"
        
        # Prepare headers
        headers = self.filter_headers(dict(request.headers))
        headers["X-Request-ID"] = request_id
        headers["X-Forwarded-For"] = request.client.host if request.client else "unknown"
        headers["X-Forwarded-Proto"] = request.url.scheme
        
        # Get request body
        body = await request.body()
        
        try:
            # Make request to backend
            response = await self.client.request(
                method=request.method,
                url=full_url,
                headers=headers,
                content=body
            )
            
            # Filter response headers
            response_headers = self.filter_headers(dict(response.headers))
            
            return Response(
                content=response.content,
                status_code=response.status_code,
                headers=response_headers,
                media_type=response.headers.get("content-type")
            )
            
        except httpx.ConnectError:
            logger.error(f"Connection failed: {target_url}")
            return JSONResponse(
                status_code=503,
                content={"error": "Service Unavailable", "message": "Cannot connect to backend"}
            )
        
        except httpx.TimeoutException:
            logger.error(f"Timeout: {target_url}")
            return JSONResponse(
                status_code=504,
                content={"error": "Gateway Timeout", "message": "Backend timeout"}
            )
        
        except Exception as e:
            logger.error(f"Proxy error: {e}")
            return JSONResponse(
                status_code=502,
                content={"error": "Bad Gateway", "message": str(e)}
            )