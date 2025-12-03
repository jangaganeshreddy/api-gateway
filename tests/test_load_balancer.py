import pytest
from gateway.core.load_balancer import LoadBalancer


def test_round_robin():
    lb = LoadBalancer(algorithm="round_robin")
    targets = [{"host": "s1", "port": 8001}, {"host": "s2", "port": 8002}]
    
    assert lb.select("test", targets).host == "s1"
    assert lb.select("test", targets).host == "s2"
    assert lb.select("test", targets).host == "s1"