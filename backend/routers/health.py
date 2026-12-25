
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


@router.get("/ready", summary="Database readiness check", responses={503: {"description": "PostGIS is not ready"}})
async def ready():
    from fastapi.responses import JSONResponse
    from backend.exception_handlers import error_payload

    if db_pool.pool is not None:
        try:
            async with db_pool.pool.connection(timeout=3) as connection:
                cursor = await connection.execute(
                    "SELECT PostGIS_Version(), to_regclass('layers'), to_regclass('features')"
                )
                version, layers, features = await cursor.fetchone()
                if version and layers and features:
                    return {"success": True, "data": {"status": "ready"}}
        except Exception:
            pass
    return JSONResponse(status_code=503, content=error_payload(
        "DATABASE_UNAVAILABLE", "PostGIS or required tables are not ready."))
