"""
Router
Matches incoming request paths to backend services.
"""

import yaml
import re
from typing import Optional
from dataclasses import dataclass


@dataclass
class RouteMatch:
    """Result of route matching."""
    service: str
    targets: list
    strip_prefix: str
    auth_required: bool
    scopes_required: list
    cache_ttl: int
    rate_limit: str


class Router:
    """Matches request paths to service configurations."""
    
    def __init__(self, config_path: str = "config/routes.yaml"):
        self.routes = []
        self.load_config(config_path)
    
    def load_config(self, path: str):
        """Load routes from YAML config."""
        try:
            with open(path, "r") as f:
                config = yaml.safe_load(f)
                self.routes = config.get("routes", [])
                self.defaults = config.get("defaults", {})
        except FileNotFoundError:
            self.routes = []
            self.defaults = {}
    
    def match(self, path: str) -> Optional[RouteMatch]:
        """Find matching route for path."""
        for route in self.routes:
            route_path = route["path"].rstrip("/")
            
            # Simple prefix matching
            if path.startswith(route_path) or path.startswith(route_path.lstrip("/")):
                return RouteMatch(
                    service=route.get("service", "unknown"),
                    targets=route.get("targets", []),
                    strip_prefix=route.get("strip_prefix", ""),
                    auth_required=route.get("auth_required", False),
                    scopes_required=route.get("scopes_required", []),
                    cache_ttl=route.get("cache_ttl", 0),
                    rate_limit=route.get("rate_limit", "100/minute")
                )
        
        return None
    
    def rewrite_path(self, path: str, strip_prefix: str) -> str:
        """Remove prefix from path before forwarding."""
        if not strip_prefix:
            return path
        
        prefix = strip_prefix.lstrip("/")
        if path.startswith(prefix):
            new_path = path[len(prefix):]
            return new_path if new_path.startswith("/") else "/" + new_path
        
        return path