
from fastapi import APIRouter, HTTPException, Query

from backend.services.landcover.landcover_service import (
    get_landcover_at_point,
    get_landcover_statistics,
)


router = APIRouter(
    prefix="/api/v1/landcover",
    tags=["Landcover"],
)


@router.get("/at-point")
async def landcover_at_point(
    lon: float = Query(..., ge=-180, le=180),
    lat: float = Query(..., ge=-90, le=90),
):
    try:
        result = get_landcover_at_point(lon=lon, lat=lat)

        return {
            "success": True,
            "data": result,
            "meta": None,
        }

    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="Landcover raster not found",
        )


@router.get("/statistics")
async def landcover_statistics():
    try:
        result = get_landcover_statistics()

        return {
            "success": True,
            "data": result,
            "meta": None,
        }

    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="Landcover raster not found",
        )
