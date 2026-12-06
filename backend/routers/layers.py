
from fastapi import APIRouter, Query
from fastapi.responses import JSONResponse

from backend.schemas.models import (
    DeletedLayer,
    ErrorResponse,
    Layer,
    LayerCreate,
    Success,
    GeometryTypeLayer,
)

from backend.services.layer_service import (
    list_layers as service_list_layers,
    get_layer as service_get_layer,
    create_layer as service_create_layer,
    delete_layer as service_delete_layer,
)


router = APIRouter(
    prefix="/api/v1/layers",
    tags=["Layers"],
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
    "",
    response_model=Success[list[Layer]],
)
def list_layers(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    geometry_type: GeometryTypeLayer | None = None,
):
    return service_list_layers(
        limit=limit,
        offset=offset,
        geometry_type=geometry_type,
    )


@router.get(
    "/{layer_id}",
    response_model=Success[Layer],
    responses={404: {"model": ErrorResponse}},
)
def get_layer(layer_id: str):
    result = service_get_layer(layer_id)

    if result is None:
        return JSONResponse(
            status_code=404,
            content=error_payload(
                "NOT_FOUND",
                "لایه یافت نشد.",
            ),
        )

    return {
        "data": result
    }


@router.post(
    "",
    response_model=Success[Layer],
    status_code=201,
    responses={
        409: {"model": ErrorResponse},
        400: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
    },
)
def create_layer(body: LayerCreate):
    result = service_create_layer(body)

    return {
        "data": result
    }


@router.delete(
    "/{layer_id}",
    response_model=Success[DeletedLayer],
    responses={404: {"model": ErrorResponse}},
)
def delete_layer(layer_id: str):
    result = service_delete_layer(layer_id)

    if result is None:
        return JSONResponse(
            status_code=404,
            content=error_payload(
                "NOT_FOUND",
                "لایه یافت نشد.",
            ),
        )

    return {
        "data": result
    }
