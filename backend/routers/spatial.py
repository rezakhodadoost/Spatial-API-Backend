
from fastapi import APIRouter, Query, Path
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


def database_error():
    return JSONResponse(
        status_code=503,
        content=error_payload(
            "DATABASE_UNAVAILABLE",
            "Database service is temporarily unavailable.",
        ),
    )


@router.get(
    "/nearby",
    response_model=Success[FeatureCollection],
    responses={
        404: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
)
async def nearby(
    lat: float = Query(..., ge=-90, le=90),
    lng: float = Query(..., ge=-180, le=180),
    radius: float = Query(..., gt=0, le=50000),
    layer_id: int | None = Query(None, gt=0),
    category: str | None = None,
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
):
    try:
        result = await service_nearby(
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

    except RuntimeError:
        return database_error()


@router.get(
    "/nearest",
    response_model=Success[FeatureCollection],
    responses={
        404: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
)
async def nearest(
    lat: float = Query(..., ge=-90, le=90),
    lng: float = Query(..., ge=-180, le=180),
    layer_id: int | None = Query(None, gt=0),
    k: int = Query(1, ge=1, le=50),
):
    try:
        result = await service_nearest(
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

    except RuntimeError:
        return database_error()


@router.post(
    "/within",
    response_model=Success[FeatureCollection],
    responses={
        404: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
)
async def within(body: WithinBody):
    try:
        result = await service_within(body)

        if result is None:
            return JSONResponse(
                status_code=404,
                content=error_payload("NOT_FOUND", "Layer not found."),
            )

        return result

    except RuntimeError:
        return database_error()


@router.post(
    "/intersects",
    response_model=Success[FeatureCollection],
    responses={
        404: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
)
async def intersects(body: IntersectsBody):
    try:
        result = await service_intersects(body)

        if result is None:
            return JSONResponse(
                status_code=404,
                content=error_payload("NOT_FOUND", "Layer not found."),
            )

        return result

    except RuntimeError:
        return database_error()


@router.get(
    "/distance",
    response_model=Success[Distance],
    responses={
        503: {"model": ErrorResponse},
    },
)
async def distance(
    from_lat: float = Query(..., ge=-90, le=90),
    from_lng: float = Query(..., ge=-180, le=180),
    to_lat: float = Query(..., ge=-90, le=90),
    to_lng: float = Query(..., ge=-180, le=180),
):
    try:
        return await service_distance(
            from_lat=from_lat,
            from_lng=from_lng,
            to_lat=to_lat,
            to_lng=to_lng,
        )

    except RuntimeError:
        return database_error()


@router.post(
    "/buffer",
    response_model=Success[BufferFeature],
    responses={
        400: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
)
async def buffer(body: BufferBody):
    try:
        return await service_buffer(body)

    except ValueError:
        return JSONResponse(
            status_code=400,
            content=error_payload(
                "INVALID_GEOMETRY",
                "Buffer geometry or parameters are invalid.",
            ),
        )
    except RuntimeError:
        return database_error()
