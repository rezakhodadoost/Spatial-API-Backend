
import asyncio
import os
import selectors
from pathlib import Path

import pytest
from dotenv import load_dotenv
from psycopg_pool import AsyncConnectionPool


# Load test database configuration explicitly.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
TEST_ENV_FILE = PROJECT_ROOT / ".env.test"

if not TEST_ENV_FILE.is_file():
    raise RuntimeError(f".env.test not found: {TEST_ENV_FILE}")

load_dotenv(TEST_ENV_FILE, override=True)

DATABASE_URL = os.getenv("DATABASE_URL", "")

if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is missing in .env.test")

if "spatial_test_db" not in DATABASE_URL:
    raise RuntimeError(
        "Database tests must use spatial_test_db."
    )


@pytest.mark.asyncio
async def test_pool():
    pool = AsyncConnectionPool(
        conninfo=DATABASE_URL,
        min_size=int(os.getenv("DB_POOL_MIN_SIZE", "2")),
        max_size=int(os.getenv("DB_POOL_MAX_SIZE", "10")),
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

                assert result[0] == "spatial_test_db", (
                    f"Wrong database: {result[0]}"
                )

    finally:
        await pool.close()
        print("POOL: CLOSED")


if __name__ == "__main__":
    if os.name == "nt":
        loop = asyncio.SelectorEventLoop(
            selectors.SelectSelector()
        )
    else:
        loop = asyncio.new_event_loop()

    asyncio.set_event_loop(loop)

    try:
        loop.run_until_complete(test_pool())
    finally:
        loop.close()
