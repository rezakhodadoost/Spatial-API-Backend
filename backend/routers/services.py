from fastapi import APIRouter, HTTPException, Query

from backend.services.service_service import (
    list_services,
    get_service,
)


router = APIRouter(
    prefix="/api/v1/services",
    tags=["Services"],
)


@router.get("")
async def get_services(
    category: str | None = Query(
        default=None,
        description="OSM feature category (fclass), e.g. pharmacy, restaurant",
    ),
    bbox: str | None = Query(
        default=None,
        description="Bounding box: minLon,minLat,maxLon,maxLat",
    ),
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
):
    try:
        result = await list_services(
            category=category,
            bbox=bbox,
            limit=limit,
            offset=offset,
        )

        if result is None:
            raise HTTPException(
                status_code=404,
                detail="Services layer is not available",
            )

        return result

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )


@router.get("/{service_id}")
async def get_service_by_id(service_id: int):
    if service_id <= 0:
        raise HTTPException(
            status_code=400,
            detail="Service ID must be positive",
        )

    try:
        result = await get_service(service_id)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Service not found",
        )

    return result
