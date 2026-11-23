
from fastapi import APIRouter, Query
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


@router.get(
    "",
    response_model=Success[FeatureCollection],
    responses={
        400: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
    },
)
def list_features(
    layer_id: str,
    bbox: str | None = None,
    category: str | None = None,
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
):
    result = service_list_features(
        layer_id=layer_id,
        bbox=bbox,
        category=category,
        limit=limit,
        offset=offset,
    )

    if result is None:
        return JSONResponse(
            status_code=404,
            content=error_payload(
                "NOT_FOUND",
                "Layer not found.",
            ),
        )

    if "error" in result:
        error = result["error"]

        return JSONResponse(
            status_code=400,
            content=error_payload(
                error["code"],
                error["message"],
                error.get("details", []),
            ),
        )

    return result


@router.get(
    "/{feature_id}",
    response_model=Success[Feature],
    responses={404: {"model": ErrorResponse}},
)
def get_feature(layer_id: str, feature_id: str):
    result = service_get_feature(layer_id, feature_id)

    if result is None:
        return JSONResponse(
            status_code=404,
            content=error_payload(
                "NOT_FOUND",
                "Feature not found.",
            ),
        )

    return {"data": result}


@router.post(
    "",
    response_model=Success[Feature],
    status_code=201,
    responses={404: {"model": ErrorResponse}},
)
def create_feature(layer_id: str, body: FeatureCreate):
    result = service_create_feature(layer_id, body)

    if result is None:
        return JSONResponse(
            status_code=404,
            content=error_payload(
                "NOT_FOUND",
                "Layer not found.",
            ),
        )

    return {"data": result}


@router.put(
    "/{feature_id}",
    response_model=Success[Feature],
    responses={404: {"model": ErrorResponse}},
)
def update_feature(
    layer_id: str,
    feature_id: str,
    body: FeatureUpdate,
):
    result = service_update_feature(
        layer_id,
        feature_id,
        body,
    )

    if result is None:
        return JSONResponse(
            status_code=404,
            content=error_payload(
                "NOT_FOUND",
                "Feature not found.",
            ),
        )

    return {"data": result}


@router.delete(
    "/{feature_id}",
    response_model=Success[Deleted],
    responses={404: {"model": ErrorResponse}},
)
def delete_feature(layer_id: str, feature_id: str):
    result = service_delete_feature(layer_id, feature_id)

    if result is None:
        return JSONResponse(
            status_code=404,
            content=error_payload(
                "NOT_FOUND",
                "Feature not found.",
            ),
        )

    return {"data": result}
