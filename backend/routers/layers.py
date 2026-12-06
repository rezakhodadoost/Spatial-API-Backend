
from fastapi import APIRouter, Query, Path
from fastapi.responses import JSONResponse
from psycopg.errors import UniqueViolation

from backend.services.vector.vector_service import (
    get_layers_from_db,
    get_layer_from_db,
    create_layer_in_db,
    delete_layer_from_db,
)

from backend.schemas.models import (
    DeletedLayer,
    ErrorResponse,
    Layer,
    LayerCreate,
    Success,
    GeometryTypeLayer,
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
    response_model=Success[list[Layer]],
    responses={503: {"model": ErrorResponse}},
)
async def list_layers(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    geometry_type: GeometryTypeLayer | None = None,
):
    try:
        return await get_layers_from_db(
            limit=limit,
            offset=offset,
            geometry_type=geometry_type,
        )

    except RuntimeError:
        return database_error()


@router.get(
    "/{layer_id}",
    response_model=Success[Layer],
    responses={
        404: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
)
async def get_layer(
    layer_id: int = Path(..., gt=0),
):
    try:
        result = await get_layer_from_db(layer_id)

        if result is None:
            return JSONResponse(
                status_code=404,
                content=error_payload("NOT_FOUND", "Layer not found."),
            )

        return {"data": result}

    except RuntimeError:
        return database_error()


@router.post(
    "",
    response_model=Success[Layer],
    status_code=201,
    responses={
        409: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
)
async def create_layer(body: LayerCreate):
    try:
        result = await create_layer_in_db(body)
        return {"data": result}

    except UniqueViolation:
        return JSONResponse(
            status_code=409,
            content=error_payload(
                "CONFLICT",
                "A layer with this name already exists.",
            ),
        )

    except RuntimeError:
        return database_error()


@router.delete(
    "/{layer_id}",
    response_model=Success[DeletedLayer],
    responses={
        404: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
)
async def delete_layer(
    layer_id: int = Path(..., gt=0),
):
    try:
        result = await delete_layer_from_db(layer_id)

        if result is None:
            return JSONResponse(
                status_code=404,
                content=error_payload("NOT_FOUND", "Layer not found."),
            )

        return {"data": result}

    except RuntimeError:
        return database_error()
