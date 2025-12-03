"""
IP Filter Middleware
Blocks denied IPs, allows trusted IPs, handles CIDR ranges.
"""

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
import ipaddress
import yaml
import logging

logger = logging.getLogger("gateway")


class IPFilterMiddleware(BaseHTTPMiddleware):
    """Filters requests based on IP allow/deny lists."""
    
    def __init__(self, app, config_path: str = "config/ip_lists.yaml"):
        super().__init__(app)
        self.config_path = config_path
        self.load_config()
    
    def load_config(self):
        """Load IP lists from config file."""
        try:
            with open(self.config_path, "r") as f:
                config = yaml.safe_load(f)
                self.deny_list = config.get("deny_list", [])
                self.allow_list = config.get("allow_list", [])
                self.admin_allow_list = config.get("admin_allow_list", [])
        except FileNotFoundError:
            self.deny_list = []
            self.allow_list = []
            self.admin_allow_list = []
    
    def ip_in_list(self, ip: str, ip_list: list) -> bool:
        """Check if IP is in list (supports CIDR notation)."""
        try:
            client_ip = ipaddress.ip_address(ip)
            for entry in ip_list:
                if "/" in entry:
                    # CIDR range
                    if client_ip in ipaddress.ip_network(entry, strict=False):
                        return True
                else:
                    # Single IP
                    if client_ip == ipaddress.ip_address(entry):
                        return True
        except ValueError:
            pass
        return False
    
    async def dispatch(self, request: Request, call_next):
        client_ip = request.client.host if request.client else "unknown"
        
        # Always allow if in allow list
        if self.ip_in_list(client_ip, self.allow_list):
            return await call_next(request)
        
        # Block if in deny list
        if self.ip_in_list(client_ip, self.deny_list):
            logger.warning(f"Blocked IP: {client_ip}")
            return JSONResponse(
                status_code=403,
                content={"error": "Forbidden", "message": "IP address blocked"}
            )
        
        # Check admin routes
        if request.url.path.startswith("/admin"):
            if not self.ip_in_list(client_ip, self.admin_allow_list):
                logger.warning(f"Admin access denied for IP: {client_ip}")
                return JSONResponse(
                    status_code=403,
                    content={"error": "Forbidden", "message": "Admin access denied"}
                )
        
        return await call_next(request)