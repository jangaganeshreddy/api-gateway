"""
Circuit Breaker
Prevents cascade failures by stopping requests to failing services.
"""

import time
from enum import Enum
from dataclasses import dataclass, field
import logging

logger = logging.getLogger("gateway")


class CircuitState(Enum):
    CLOSED = "closed"      # Normal, requests pass through
    OPEN = "open"          # Failing, requests blocked
    HALF_OPEN = "half_open"  # Testing, one request allowed


@dataclass
class CircuitStats:
    """Tracks failures for a service."""
    failures: int = 0
    successes: int = 0
    last_failure_time: float = 0
    state: CircuitState = CircuitState.CLOSED


class CircuitBreaker:
    """Circuit breaker per service."""
    
    def __init__(self, failure_threshold: int = 5, recovery_timeout: int = 30):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.circuits: dict[str, CircuitStats] = {}
    
    def get_circuit(self, service: str) -> CircuitStats:
        """Get or create circuit for service."""
        if service not in self.circuits:
            self.circuits[service] = CircuitStats()
        return self.circuits[service]
    
    def can_execute(self, service: str) -> bool:
        """Check if request can proceed."""
        circuit = self.get_circuit(service)
        
        if circuit.state == CircuitState.CLOSED:
            return True
        
        if circuit.state == CircuitState.OPEN:
            # Check if recovery timeout passed
            if time.time() - circuit.last_failure_time >= self.recovery_timeout:
                circuit.state = CircuitState.HALF_OPEN
                logger.info(f"Circuit {service}: OPEN → HALF_OPEN")
                return True
            return False
        
        # HALF_OPEN: allow one request
        return True
    
    def record_success(self, service: str):
        """Record successful request."""
        circuit = self.get_circuit(service)
        
        if circuit.state == CircuitState.HALF_OPEN:
            circuit.state = CircuitState.CLOSED
            circuit.failures = 0
            logger.info(f"Circuit {service}: HALF_OPEN → CLOSED")
        
        circuit.successes += 1
    
    def record_failure(self, service: str):
        """Record failed request."""
        circuit = self.get_circuit(service)
        circuit.failures += 1
        circuit.last_failure_time = time.time()
        
        if circuit.state == CircuitState.HALF_OPEN:
            circuit.state = CircuitState.OPEN
            logger.warning(f"Circuit {service}: HALF_OPEN → OPEN")
        
        elif circuit.state == CircuitState.CLOSED:
            if circuit.failures >= self.failure_threshold:
                circuit.state = CircuitState.OPEN
                logger.warning(f"Circuit {service}: CLOSED → OPEN (failures: {circuit.failures})")
    
    def get_state(self, service: str) -> CircuitState:
        """Get current circuit state."""
        return self.get_circuit(service).state