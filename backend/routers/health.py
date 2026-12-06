
from datetime import datetime, timezone

from fastapi import APIRouter

from backend.db import pool as db_pool
from backend.schemas.models import Health, Success


router = APIRouter(
    prefix="/api/v1",
    tags=["Health"],
)


@router.get("/health", response_model=Success[Health])
async def health():
    database_status = "not_configured"

    if db_pool.pool is not None:
        try:
            async with db_pool.pool.connection() as connection:
                await connection.execute("SELECT 1")

            database_status = "connected"

        except Exception:
            database_status = "disconnected"

    return {
        "data": {
            "status": "ok",
            "database": database_status,
            "version": "1.0.0",
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
    }
