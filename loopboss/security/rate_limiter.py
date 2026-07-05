"""Per-user rate limiting via Redis."""
import os

import redis.asyncio as aioredis

MAX_MESSAGES_PER_HOUR = 30
MAX_LOOP_RUNS_PER_DAY = 3

_redis_client: aioredis.Redis | None = None


def _get_client() -> aioredis.Redis:
    global _redis_client
    if _redis_client is None:
        _redis_client = aioredis.from_url(os.environ.get("REDIS_URL", "redis://localhost:6379"))
    return _redis_client


async def check_message_rate_limit(user_id: str) -> bool:
    """Returns True if the message is allowed, False if the user is over budget."""
    client = _get_client()
    key = f"ratelimit:messages:{user_id}"
    count = await client.incr(key)
    if count == 1:
        await client.expire(key, 3600)
    return count <= MAX_MESSAGES_PER_HOUR


async def check_loop_run_rate_limit(user_id: str) -> bool:
    """Returns True if another loop run is allowed today for this user."""
    client = _get_client()
    key = f"ratelimit:loopruns:{user_id}"
    count = await client.incr(key)
    if count == 1:
        await client.expire(key, 86400)
    return count <= MAX_LOOP_RUNS_PER_DAY
