import pytest
import fakeredis.aioredis


@pytest.mark.asyncio
async def test_under_limit():
    client = fakeredis.aioredis.FakeRedis(decode_responses=True)
    for _ in range(5):
        await client.incr("ratelimit:ip:test")
    assert int(await client.get("ratelimit:ip:test")) < 100