
from psycopg_pool import AsyncConnectionPool

from backend.config.settings import settings


pool: AsyncConnectionPool | None = None


async def open_pool() -> None:
    global pool

    if not settings.DATABASE_URL:
        return

    pool = AsyncConnectionPool(
        conninfo=settings.DATABASE_URL,
        min_size=settings.DB_POOL_MIN_SIZE,
        max_size=settings.DB_POOL_MAX_SIZE,
        open=False,
    )

    await pool.open()


async def close_pool() -> None:
    global pool

    if pool is not None:
        await pool.close()
        pool = None
