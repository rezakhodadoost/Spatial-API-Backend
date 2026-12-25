
from datetime import date as Date
from fastapi import APIRouter, Query, Path
from fastapi.responses import JSONResponse

from backend.schemas.models import (
    ErrorResponse,
    Feature,
    FeatureCollection,
    FeatureCreate,
    FeatureUpdate,
    Success,
    Deleted,
)

from backend.services.feature_service import (
    list_features as service_list_features,
    get_feature as service_get_feature,
    create_feature as service_create_feature,
    update_feature as service_update_feature,
    delete_feature as service_delete_feature,
)

router = APIRouter(
    prefix="/api/v1/layers/{layer_id}/features",
    tags=["Features"],
)


def error_payload(code: str, message: str, details=None):
    return {
        "success": False,
        "error": {
            "code": code,
            "message": message,
            "details": details or [],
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
    "",
    response_model=Success[FeatureCollection],
    responses={
        400: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
)
async def list_features(
    layer_id: int = Path(..., gt=0),
    bbox: str | None = None,
    category: str | None = None,
    class_filter: str | None = Query(None, alias="class", description="Filter by feature class (properties.fclass)"),
    date_filter: Date | None = Query(None, alias="date", description="Filter by layer source date (YYYY-MM-DD)"),
    simplify_tolerance: float = Query(0, ge=0, le=0.01, description="Optional topology-preserving geometry simplification in WGS84 degrees; zero returns full geometry."),
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
):
    try:
        result = await service_list_features(
            layer_id=layer_id,
            bbox=bbox,
            category=category,
            class_filter=class_filter,
            source_date=date_filter,
            simplify_tolerance=simplify_tolerance,
            limit=limit,
            offset=offset,
        )

        if result is None:
            return JSONResponse(
                status_code=404,
                content=error_payload("NOT_FOUND", "Layer not found."),
            )

        return result

    except ValueError:
        return JSONResponse(
            status_code=400,
            content=error_payload(
                "INVALID_BBOX",
                "Bounding box parameters are invalid.",
            ),
        )
    except RuntimeError:
        return database_error()


@router.get(
    "/{feature_id}",
    response_model=Success[Feature],
    responses={
        404: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
)
async def get_feature(
    layer_id: int = Path(..., gt=0),
    feature_id: int = Path(..., gt=0),
):
    try:
        result = await service_get_feature(layer_id, feature_id)

        if result is None:
            return JSONResponse(
                status_code=404,
                content=error_payload("NOT_FOUND", "Feature not found."),
            )

        return {"data": result}

    except RuntimeError:
        return database_error()


@router.post(
    "",
    response_model=Success[Feature],
    status_code=201,
    responses={
        400: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
)
async def create_feature(
    body: FeatureCreate,
    layer_id: int = Path(..., gt=0),
):
    try:
        result = await service_create_feature(layer_id, body)

        if result is None:
            return JSONResponse(
                status_code=404,
                content=error_payload("NOT_FOUND", "Layer not found."),
            )

        return {"data": result}

    except ValueError:
        return JSONResponse(
            status_code=400,
            content=error_payload(
                "INVALID_GEOMETRY",
                "Feature geometry does not match the layer geometry type.",
            ),
        )
    except RuntimeError:
        return database_error()


@router.put(
    "/{feature_id}",
    response_model=Success[Feature],
    responses={
        400: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
)
async def update_feature(
    body: FeatureUpdate,
    layer_id: int = Path(..., gt=0),
    feature_id: int = Path(..., gt=0),
):
    try:
        result = await service_update_feature(
            layer_id,
            feature_id,
            body,
        )

        if result is None:
            return JSONResponse(
                status_code=404,
                content=error_payload("NOT_FOUND", "Feature not found."),
            )

        return {"data": result}

    except ValueError:
        return JSONResponse(
            status_code=400,
            content=error_payload(
                "INVALID_GEOMETRY",
                "Feature geometry does not match the layer geometry type.",
            ),
        )
    except RuntimeError:
        return database_error()


@router.delete(
    "/{feature_id}",
    response_model=Success[Deleted],
    responses={
        404: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
)
async def delete_feature(
    layer_id: int = Path(..., gt=0),
    feature_id: int = Path(..., gt=0),
):
    try:
        result = await service_delete_feature(layer_id, feature_id)

        if result is None:
            return JSONResponse(
                status_code=404,
                content=error_payload("NOT_FOUND", "Feature not found."),
            )

        return {"data": result}

    except RuntimeError:
        return database_error()
