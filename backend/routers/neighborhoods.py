
from fastapi import APIRouter, HTTPException, Query

from backend.services.neighborhood_service import (
    get_neighborhood,
    list_neighborhoods,
)


router = APIRouter(
    prefix="/api/v1/neighborhoods",
    tags=["Neighborhoods"],
)


@router.get("")
async def get_neighborhoods(
    bbox: str | None = Query(
        default=None,
        description="Bounding box: minLon,minLat,maxLon,maxLat",
    ),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
):
    try:
        result = await list_neighborhoods(
            bbox=bbox,
            limit=limit,
            offset=offset,
        )

        if result is None:
            raise HTTPException(
                status_code=404,
                detail="Neighborhood layer is not available",
            )

        return result

    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc


@router.get("/{neighborhood_id}")
async def get_neighborhood_by_id(neighborhood_id: int):
    if neighborhood_id <= 0:
        raise HTTPException(
            status_code=400,
            detail="Neighborhood ID must be positive",
        )

    try:
        result = await get_neighborhood(neighborhood_id)

        if result is None:
            raise HTTPException(
                status_code=404,
                detail="Neighborhood not found",
            )

        return result

    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
