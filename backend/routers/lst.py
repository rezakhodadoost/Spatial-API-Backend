
from fastapi import APIRouter, HTTPException, Query

from backend.services.lst.lst_service import (
    get_lst_at_point,
    get_lst_statistics,
)


router = APIRouter(
    prefix="/api/v1/lst",
    tags=["LST"],
)


@router.get("/at-point")
def lst_at_point(
    lon: float = Query(..., ge=-180, le=180),
    lat: float = Query(..., ge=-90, le=90),
):
    try:
        result = get_lst_at_point(lon, lat)

        return {
            "success": True,
            "data": result,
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
def lst_statistics():
    try:
        result = get_lst_statistics()

        return {
            "success": True,
            "data": result,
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
