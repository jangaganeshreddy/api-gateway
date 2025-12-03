"""
Load Tester
"""

import asyncio
import httpx
import time
import argparse


async def make_request(client: httpx.AsyncClient, url: str, headers: dict):
    start = time.time()
    try:
        response = await client.get(url, headers=headers)
        return {"status": response.status_code, "latency": (time.time() - start) * 1000}
    except Exception as e:
        return {"status": 0, "latency": 0, "error": str(e)}


async def run_load_test(url: str, total_requests: int, concurrency: int, token: str = ""):
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    
    async with httpx.AsyncClient() as client:
        tasks = [make_request(client, url, headers) for _ in range(total_requests)]
        results = await asyncio.gather(*tasks)
    
    successful = [r for r in results if r["status"] == 200]
    latencies = [r["latency"] for r in successful]
    
    print(f"\nTotal: {total_requests}, Success: {len(successful)}, Failed: {len(results) - len(successful)}")
    if latencies:
        print(f"Avg: {sum(latencies)/len(latencies):.2f}ms, Min: {min(latencies):.2f}ms, Max: {max(latencies):.2f}ms")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://localhost:8000/health")
    parser.add_argument("--requests", type=int, default=100)
    parser.add_argument("--concurrency", type=int, default=10)
    parser.add_argument("--token", default="")
    args = parser.parse_args()
    
    asyncio.run(run_load_test(args.url, args.requests, args.concurrency, args.token))