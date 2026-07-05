"""Create all tables on startup."""
import asyncio
import logging

from db.models import CREATE_TABLES_SQL
from db.postgres import get_pool

logger = logging.getLogger(__name__)


async def run_migrations() -> None:
    pool = get_pool()
    async with pool.acquire() as conn:
        await conn.execute(CREATE_TABLES_SQL)
    logger.info("Migrations applied")


if __name__ == "__main__":
    from db.postgres import init_pool

    async def _main():
        await init_pool()
        await run_migrations()

    asyncio.run(_main())
