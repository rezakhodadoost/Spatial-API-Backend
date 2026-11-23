
from fastapi import APIRouter, Query
from fastapi.responses import JSONResponse

from backend.schemas.models import (
    BufferBody,
    BufferFeature,
    Distance,
    ErrorResponse,
    FeatureCollection,
    IntersectsBody,
    Success,
    WithinBody,
)

from backend.services.spatial_service import (
    nearby as service_nearby,
    nearest as service_nearest,
    within as service_within,
    intersects as service_intersects,
    distance as service_distance,
    buffer as service_buffer,
)


router = APIRouter(
    prefix="/api/v1/spatial",
    tags=["Spatial"],
)


def error_payload(code: str, message: str):
    return {
        "success": False,
        "error": {
            "code": code,
            "message": message,
            "details": [],
        },
    }


@router.get(
    "/nearby",
    response_model=Success[FeatureCollection],
    responses={404: {"model": ErrorResponse}},
)
def nearby(
    lat: float = Query(..., ge=-90, le=90),
    lng: float = Query(..., ge=-180, le=180),
    radius: float = Query(..., gt=0, le=50000, description="متر"),
    layer_id: str | None = None,
    category: str | None = None,
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
):
    result = service_nearby(
        lat=lat,
        lng=lng,
        radius=radius,
        layer_id=layer_id,
        category=category,
        limit=limit,
        offset=offset,
    )

    if result is None:
        return JSONResponse(
            status_code=404,
            content=error_payload("NOT_FOUND", "Layer not found."),
        )

    return result


@router.get(
    "/nearest",
    response_model=Success[FeatureCollection],
    responses={404: {"model": ErrorResponse}},
)
def nearest(
    lat: float = Query(..., ge=-90, le=90),
    lng: float = Query(..., ge=-180, le=180),
    layer_id: str | None = None,
    k: int = Query(1, ge=1, le=50),
):
    result = service_nearest(
        lat=lat,
        lng=lng,
        layer_id=layer_id,
        k=k,
    )

    if result is None:
        return JSONResponse(
            status_code=404,
            content=error_payload("NOT_FOUND", "Layer not found."),
        )

    return result


@router.post(
    "/within",
    response_model=Success[FeatureCollection],
    responses={
        413: {"model": ErrorResponse},
        400: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
    },
)
def within(body: WithinBody):
    result = service_within(body)

    if result is None:
        return JSONResponse(
            status_code=404,
            content=error_payload("NOT_FOUND", "Layer not found."),
        )

    return result


@router.post(
    "/intersects",
    response_model=Success[FeatureCollection],
    responses={
        404: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
    },
)
def intersects(body: IntersectsBody):
    result = service_intersects(body)

    if result is None:
        return JSONResponse(
            status_code=404,
            content=error_payload("NOT_FOUND", "Layer not found."),
        )

    return result


@router.get(
    "/distance",
    response_model=Success[Distance],
)
def distance(
    from_lat: float = Query(..., ge=-90, le=90),
    from_lng: float = Query(..., ge=-180, le=180),
    to_lat: float = Query(..., ge=-90, le=90),
    to_lng: float = Query(..., ge=-180, le=180),
):
    return service_distance(
        from_lat=from_lat,
        from_lng=from_lng,
        to_lat=to_lat,
        to_lng=to_lng,
    )


@router.post(
    "/buffer",
    response_model=Success[BufferFeature],
    responses={
        400: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
    },
)
def buffer(body: BufferBody):
    return service_buffer(body)
