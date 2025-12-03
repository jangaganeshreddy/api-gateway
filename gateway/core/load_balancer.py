"""
Load Balancer
Distributes requests across multiple backend instances.
"""

from typing import Optional
from dataclasses import dataclass, field
import threading
import time


@dataclass
class Target:
    """Backend service instance."""
    host: str
    port: int
    weight: int = 1
    healthy: bool = True
    active_connections: int = 0
    
    @property
    def url(self) -> str:
        return f"http://{self.host}:{self.port}"


class LoadBalancer:
    """Selects backend target using various algorithms."""
    
    def __init__(self, algorithm: str = "round_robin"):
        self.algorithm = algorithm
        self.current_index: dict[str, int] = {}  # per-service index
        self.lock = threading.Lock()
    
    def select(self, service: str, targets: list[dict]) -> Optional[Target]:
        """Select a target for the service."""
        if not targets:
            return None
        
        # Convert dicts to Target objects
        target_objs = [
            Target(
                host=t["host"],
                port=t["port"],
                weight=t.get("weight", 1)
            )
            for t in targets
        ]
        
        # Filter healthy targets
        healthy = [t for t in target_objs if t.healthy]
        if not healthy:
            return None
        
        if self.algorithm == "round_robin":
            return self._round_robin(service, healthy)
        elif self.algorithm == "weighted":
            return self._weighted_round_robin(service, healthy)
        elif self.algorithm == "least_connections":
            return self._least_connections(healthy)
        else:
            return healthy[0]
    
    def _round_robin(self, service: str, targets: list[Target]) -> Target:
        """Simple round-robin selection."""
        with self.lock:
            if service not in self.current_index:
                self.current_index[service] = 0
            
            index = self.current_index[service] % len(targets)
            self.current_index[service] = index + 1
            
            return targets[index]
    
    def _weighted_round_robin(self, service: str, targets: list[Target]) -> Target:
        """Weighted round-robin based on weight values."""
        # Expand list based on weights
        weighted_list = []
        for target in targets:
            weighted_list.extend([target] * target.weight)
        
        return self._round_robin(service, weighted_list)
    
    def _least_connections(self, targets: list[Target]) -> Target:
        """Select target with fewest active connections."""
        return min(targets, key=lambda t: t.active_connections)
    
    def mark_unhealthy(self, service: str, host: str, port: int):
        """Mark a target as unhealthy."""
        # In production, this would update shared state
        pass
    
    def mark_healthy(self, service: str, host: str, port: int):
        """Mark a target as healthy."""
        pass