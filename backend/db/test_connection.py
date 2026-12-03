
import asyncio
import selectors

from psycopg_pool import AsyncConnectionPool

from backend.config.settings import settings


async def test_pool():
    pool = AsyncConnectionPool(
        conninfo=settings.DATABASE_URL,
        min_size=settings.DB_POOL_MIN_SIZE,
        max_size=settings.DB_POOL_MAX_SIZE,
        open=False,
    )

    try:
        await pool.open()

        async with pool.connection() as connection:
            async with connection.cursor() as cursor:
                await cursor.execute(
                    """
                    SELECT
                        current_database(),
                        version(),
                        PostGIS_Full_Version()
                    """
                )

                result = await cursor.fetchone()

                print("POOL: SUCCESS")
                print("Database:", result[0])
                print("PostgreSQL:", result[1])
                print("PostGIS:", result[2])

    finally:
        await pool.close()
        print("POOL: CLOSED")


if __name__ == "__main__":
    loop = asyncio.SelectorEventLoop(
        selectors.SelectSelector()
    )

    asyncio.set_event_loop(loop)

    try:
        loop.run_until_complete(test_pool())
    finally:
        loop.close()
