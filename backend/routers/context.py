
from fastapi import APIRouter, HTTPException, Query

from backend.services.context_service import get_context


router = APIRouter(
    prefix="/api/v1/context",
    tags=["Context"],
)


@router.get("")
async def context_endpoint(
    lon: float = Query(..., ge=-180, le=180),
    lat: float = Query(..., ge=-90, le=90),
    radius: float = Query(500, gt=0, le=5000),
    services_limit: int = Query(10, ge=1, le=100),
):
    try:
        result = await get_context(
            lon=lon,
            lat=lat,
            radius=radius,
            services_limit=services_limit,
        )

        return {
            "success": True,
            "data": result,
            "meta": None,
        }

    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
