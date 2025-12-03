import pytest
from gateway.resilience.circuit_breaker import CircuitBreaker, CircuitState


def test_opens_at_threshold():
    breaker = CircuitBreaker(failure_threshold=3)
    for _ in range(3):
        breaker.record_failure("test")
    assert breaker.get_state("test") == CircuitState.OPEN


def test_blocks_when_open():
    breaker = CircuitBreaker(failure_threshold=3)
    for _ in range(3):
        breaker.record_failure("test")
    assert breaker.can_execute("test") == False