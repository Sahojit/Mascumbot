"""Celery task definitions — each wraps a loop run with a Redis distributed lock."""
import asyncio
import logging
import os

import redis

from db.postgres import close_pool, init_pool
from workers.celery_app import celery_app

logger = logging.getLogger(__name__)

LOCK_TTL_SECONDS = 300
_redis_client = redis.Redis.from_url(os.environ.get("REDIS_URL", "redis://localhost:6379"))


def _run_async(coro):
    return asyncio.run(coro)


async def _with_pool(coro_factory):
    await init_pool()
    try:
        await coro_factory()
    finally:
        await close_pool()


def _run_locked(user_id: str, loop_type: str, scheduled_time: str, runner) -> None:
    lock_key = f"lock:{user_id}:{loop_type}"
    idempotency_key = f"{user_id}:{loop_type}:{scheduled_time}"

    acquired = _redis_client.set(lock_key, "1", nx=True, ex=LOCK_TTL_SECONDS)
    if not acquired:
        logger.info("Lock %s already held — skipping run", lock_key)
        return

    try:
        _run_async(_with_pool(lambda: runner(user_id, idempotency_key)))
    finally:
        _redis_client.delete(lock_key)


@celery_app.task(name="workers.tasks.run_morning_loop_task")
def run_morning_loop_task(user_id: str, scheduled_time: str) -> None:
    from loops.morning_loop import run_morning_loop

    _run_locked(user_id, "morning", scheduled_time, run_morning_loop)


@celery_app.task(name="workers.tasks.run_checker_loop_task")
def run_checker_loop_task(user_id: str, scheduled_time: str) -> None:
    from loops.checker_loop import run_checker_loop

    _run_locked(user_id, "checker", scheduled_time, run_checker_loop)


@celery_app.task(name="workers.tasks.run_evening_loop_task")
def run_evening_loop_task(user_id: str, scheduled_time: str) -> None:
    from loops.evening_loop import run_evening_loop

    _run_locked(user_id, "evening", scheduled_time, run_evening_loop)
