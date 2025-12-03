"""
Simulate Failures - Test circuit breaker
"""

import asyncio
import httpx
import argparse


async def simulate_failures(gateway_url: str, requests: int, token: str):
    url = f"{gateway_url}/api/v1/orders"
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    
    stats = {"success": 0, "fail": 0, "circuit_open": 0}
    
    async with httpx.AsyncClient() as client:
        for i in range(requests):
            try:
                response = await client.get(url, headers=headers)
                if response.status_code == 200:
                    stats["success"] += 1
                    print(f"[{i+1}] ✓ Success")
                elif response.status_code == 503:
                    if "circuit" in response.text.lower():
                        stats["circuit_open"] += 1
                        print(f"[{i+1}] ⚡ Circuit Open")
                    else:
                        stats["fail"] += 1
                        print(f"[{i+1}] ✗ Service Failed")
            except Exception as e:
                stats["fail"] += 1
            
            await asyncio.sleep(0.1)
    
    print(f"\nSuccess: {stats['success']}, Failed: {stats['fail']}, Circuit Open: {stats['circuit_open']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--gateway", default="http://localhost:8000")
    parser.add_argument("--requests", type=int, default=20)
    parser.add_argument("--token", default="")
    args = parser.parse_args()
    
    asyncio.run(simulate_failures(args.gateway, args.requests, args.token))