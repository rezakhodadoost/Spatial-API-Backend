
from fastapi import APIRouter, HTTPException, Query

from backend.services.ndvi.ndvi_service import (
    get_ndvi_at_point,
    get_ndvi_statistics,
)


router = APIRouter(
    prefix="/api/v1/ndvi",
    tags=["NDVI"],
)


@router.get("/at-point")
def ndvi_at_point(
    lon: float = Query(..., ge=-180, le=180),
    lat: float = Query(..., ge=-90, le=90),
):
    try:
        return {
            "success": True,
            "data": get_ndvi_at_point(lon, lat),
        }

    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )


@router.get("/statistics")
def ndvi_statistics():
    try:
        return {
            "success": True,
            "data": get_ndvi_statistics(),
        }

    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=500,
            detail=str(exc),
        )
