"""
GatewayX - API Gateway Entry Point
This is the main file that initializes and runs the API gateway.
"""

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import httpx
import redis.asyncio as redis
import yaml
import logging
import time
import uuid

# ============== LOGGING SETUP ==============
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
logger = logging.getLogger("gateway")

# ============== GLOBAL STATE ==============
# These will be initialized on startup
redis_client: redis.Redis = None
http_client: httpx.AsyncClient = None
routes_config: dict = None


# ============== LIFESPAN (Startup/Shutdown) ==============
@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Handles startup and shutdown events.
    - Startup: Connect to Redis, create HTTP client, load routes
    - Shutdown: Close connections gracefully
    """
    global redis_client, http_client, routes_config
    
    # === STARTUP ===
    logger.info("Starting GatewayX...")
    
    # Connect to Redis
    try:
        redis_client = redis.Redis(host="redis", port=6379, decode_responses=True)
        await redis_client.ping()
        logger.info("Connected to Redis")
    except Exception as e:
        logger.error(f"Redis connection failed: {e}")
        # Continue without Redis - rate limiting/caching won't work
        redis_client = None
    
    # Create HTTP client for proxying requests
    http_client = httpx.AsyncClient(timeout=30.0)
    logger.info("HTTP client initialized")
    
    # Load routes configuration
    try:
        with open("config/routes.yaml", "r") as f:
            routes_config = yaml.safe_load(f)
        logger.info(f"Loaded {len(routes_config.get('routes', []))} routes")
    except FileNotFoundError:
        logger.warning("routes.yaml not found, using empty config")
        routes_config = {"routes": []}
    
    logger.info("GatewayX started successfully")
    
    yield  # Application runs here
    
    # === SHUTDOWN ===
    logger.info("Shutting down GatewayX...")
    
    if http_client:
        await http_client.aclose()
        logger.info("HTTP client closed")
    
    if redis_client:
        await redis_client.close()
        logger.info("Redis connection closed")
    
    logger.info("GatewayX shutdown complete")


# ============== FASTAPI APP ==============
app = FastAPI(
    title="GatewayX",
    description="Enterprise API Gateway",
    version="1.0.0",
    lifespan=lifespan
)


# ============== MIDDLEWARE: Request Logging ==============
@app.middleware("http")
async def logging_middleware(request: Request, call_next):
    """
    First middleware - logs every request with timing.
    Adds unique request ID for tracing.
    """
    request_id = str(uuid.uuid4())[:8]
    start_time = time.time()
    
    # Attach request_id to request state for other middlewares
    request.state.request_id = request_id
    
    # Log incoming request
    logger.info(f"[{request_id}] → {request.method} {request.url.path} | IP: {request.client.host}")
    
    # Process request
    response = await call_next(request)
    
    # Calculate duration
    duration_ms = (time.time() - start_time) * 1000
    
    # Log response
    logger.info(f"[{request_id}] ← {response.status_code} | {duration_ms:.2f}ms")
    
    # Add request ID to response headers
    response.headers["X-Request-ID"] = request_id
    
    return response


# ============== MIDDLEWARE: IP Filter ==============
@app.middleware("http")
async def ip_filter_middleware(request: Request, call_next):
    """
    Second middleware - blocks denied IPs.
    """
    client_ip = request.client.host
    
    # Load IP deny list (in production, cache this)
    deny_list = []
    try:
        with open("config/ip_lists.yaml", "r") as f:
            ip_config = yaml.safe_load(f)
            deny_list = ip_config.get("deny_list", [])
    except FileNotFoundError:
        pass  # No IP config, allow all
    
    if client_ip in deny_list:
        logger.warning(f"Blocked IP: {client_ip}")
        return JSONResponse(
            status_code=403,
            content={"error": "Forbidden", "message": "IP address blocked"}
        )
    
    return await call_next(request)


# ============== MIDDLEWARE: Rate Limiting ==============
@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    """
    Third middleware - enforces rate limits using Redis.
    Sliding window: 100 requests per minute per IP.
    """
    if not redis_client:
        return await call_next(request)  # Skip if Redis unavailable
    
    client_ip = request.client.host
    rate_limit_key = f"ratelimit:{client_ip}"
    
    try:
        # Get current request count
        current_count = await redis_client.get(rate_limit_key)
        current_count = int(current_count) if current_count else 0
        
        # Check limit (100 requests per minute)
        limit = 100
        if current_count >= limit:
            logger.warning(f"Rate limit exceeded for IP: {client_ip}")
            return JSONResponse(
                status_code=429,
                content={"error": "Too Many Requests", "message": "Rate limit exceeded"},
                headers={
                    "X-RateLimit-Limit": str(limit),
                    "X-RateLimit-Remaining": "0",
                    "Retry-After": "60"
                }
            )
        
        # Increment counter with 60 second expiry
        pipe = redis_client.pipeline()
        pipe.incr(rate_limit_key)
        pipe.expire(rate_limit_key, 60)
        await pipe.execute()
        
        # Process request
        response = await call_next(request)
        
        # Add rate limit headers
        response.headers["X-RateLimit-Limit"] = str(limit)
        response.headers["X-RateLimit-Remaining"] = str(limit - current_count - 1)
        
        return response
        
    except Exception as e:
        logger.error(f"Rate limiting error: {e}")
        return await call_next(request)  # Allow request on error


# ============== HEALTH CHECK ENDPOINT ==============
@app.get("/health")
async def health_check():
    """Health check endpoint for monitoring."""
    redis_status = "connected" if redis_client else "disconnected"
    return {
        "status": "healthy",
        "service": "GatewayX",
        "redis": redis_status
    }


# ============== MAIN GATEWAY ROUTE ==============
@app.api_route("/{path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
async def gateway_proxy(request: Request, path: str):
    """
    Main gateway endpoint - routes all requests to backend services.
    """
    # Find matching route
    target_service = None
    matched_route = None
    
    for route in routes_config.get("routes", []):
        route_path = route["path"].rstrip("*").rstrip("/")
        if path.startswith(route_path.lstrip("/")):
            target_service = route
            matched_route = route_path
            break
    
    if not target_service:
        return JSONResponse(
            status_code=404,
            content={"error": "Not Found", "message": f"No route for /{path}"}
        )
    
    # Select target (simple round-robin for now)
    targets = target_service.get("targets", [])
    if not targets:
        return JSONResponse(
            status_code=503,
            content={"error": "Service Unavailable", "message": "No targets configured"}
        )
    
    # Use first target (load balancing will be added later)
    target = targets[0]
    target_url = f"http://{target['host']}:{target['port']}"
    
    # Rewrite path (remove prefix if configured)
    strip_prefix = target_service.get("strip_prefix", "")
    backend_path = path
    if strip_prefix and path.startswith(strip_prefix.lstrip("/")):
        backend_path = path[len(strip_prefix.lstrip("/")):]
    
    # Remove leading slash from backend_path to avoid double slash
    backend_path = backend_path.lstrip("/")
    
    # Build full URL
    full_url = f"{target_url}/{backend_path}"
    if request.url.query:
        full_url += f"?{request.url.query}"
    
    # Forward request
    try:
        # Get request body
        body = await request.body()
        
        # Forward headers (filter hop-by-hop headers)
        headers = dict(request.headers)
        headers.pop("host", None)
        headers["X-Request-ID"] = request.state.request_id
        headers["X-Forwarded-For"] = request.client.host
        
        # Make request to backend
        response = await http_client.request(
            method=request.method,
            url=full_url,
            headers=headers,
            content=body
        )
        
        # Return response
        return Response(
            content=response.content,
            status_code=response.status_code,
            headers=dict(response.headers),
            media_type=response.headers.get("content-type")
        )
        
    except httpx.ConnectError:
        logger.error(f"Cannot connect to {target_url}")
        return JSONResponse(
            status_code=503,
            content={"error": "Service Unavailable", "message": "Backend service unreachable"}
        )
    except httpx.TimeoutException:
        logger.error(f"Timeout connecting to {target_url}")
        return JSONResponse(
            status_code=504,
            content={"error": "Gateway Timeout", "message": "Backend service timeout"}
        )
    except Exception as e:
        logger.error(f"Proxy error: {e}")
        return JSONResponse(
            status_code=500,
            content={"error": "Internal Server Error", "message": str(e)}
        )


# ============== RUN SERVER ==============
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)