"""asyncpg connection pool for LoopBoss."""
import os
import uuid
from typing import Any

import asyncpg

_pool: asyncpg.Pool | None = None


def to_dict(row: asyncpg.Record) -> dict[str, Any]:
    """Convert an asyncpg Record to a plain dict, stringifying UUID columns.

    asyncpg returns uuid.UUID objects for UUID columns, which breaks anything
    downstream that JSON-serializes ids (RedBeat, Celery task args, Redis keys).
    """
    return {k: (str(v) if isinstance(v, uuid.UUID) else v) for k, v in dict(row).items()}


async def init_pool() -> asyncpg.Pool:
    global _pool
    if _pool is None:
        dsn = os.environ["DATABASE_URL"].replace("postgresql+asyncpg://", "postgresql://")
        _pool = await asyncpg.create_pool(dsn=dsn, min_size=2, max_size=10)
    return _pool


def get_pool() -> asyncpg.Pool:
    if _pool is None:
        raise RuntimeError("Postgres pool not initialized — call init_pool() first")
    return _pool


async def close_pool() -> None:
    global _pool
    if _pool is not None:
        await _pool.close()
        _pool = None
