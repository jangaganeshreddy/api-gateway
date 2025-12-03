# Testing Guide

## Quick Tests

1. Health: `curl localhost:8000/health`
2. Login: `curl -X POST .../auth/login -d '{"username":"user1","password":"pass123"}'`
3. Products: `curl .../products -H "Authorization: Bearer $TOKEN"`
4. Rate Limit: Send 110 requests, see 429 after 100
5. Circuit Breaker: `FLAKY_MODE=true` + simulate_failure.py
6. Load Balancing: Check logs, requests alternate between replicas

## Unit Tests
```bash
cd tests && pytest -v
```