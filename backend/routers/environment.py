"""GET /api/v1/ndvi and /api/v1/lst (point value or bbox statistics)."""

from fastapi import APIRouter, Query

from backend.api_errors import ValidationFailedError
from backend.schemas.environment import IndexResponse
from backend.schemas.models import ErrorResponse
from backend.services import environment_service
from backend.services.filters import BBOX_FORMAT, build_date_filter, parse_bbox, resolve_mode

router = APIRouter(prefix="/api/v1", tags=["NDVI / LST"])

_ERRORS = {
    400: {"model": ErrorResponse, "description": "Invalid or too large bbox"},
    422: {"model": ErrorResponse, "description": "Invalid parameters"},
    503: {"model": ErrorResponse, "description": "Database unavailable"},
}


def _handle(kind, lat, lon, bbox, date, date_from, date_to):
    mode = resolve_mode(lat, lon, bbox)
    flt = build_date_filter(date, date_from, date_to)
    if mode == "point":
        return {"data": environment_service.get_point(kind, lat, lon, flt)}
    box = parse_bbox(bbox)
    return {"data": environment_service.get_area(kind, box, flt)}


@router.get(
    "/ndvi",
    response_model=IndexResponse,
    summary="NDVI at a point (pixel value) or inside a bbox (statistics)",
    responses=_ERRORS,
)
def get_ndvi(
    lat: float | None = Query(None, ge=-90, le=90),
    lon: float | None = Query(None, ge=-180, le=180),
    bbox: str | None = Query(None, description=f"Order: {BBOX_FORMAT}"),
    date: str | None = Query(None, description="Exact observation date, YYYY-MM-DD"),
    date_from: str | None = Query(None),
    date_to: str | None = Query(None),
):
    return _handle("ndvi", lat, lon, bbox, date, date_from, date_to)


@router.get(
    "/lst",
    response_model=IndexResponse,
    summary="Land surface temperature (degC) at a point or inside a bbox",
    responses=_ERRORS,
)
def get_lst(
    lat: float | None = Query(None, ge=-90, le=90),
    lon: float | None = Query(None, ge=-180, le=180),
    bbox: str | None = Query(None, description=f"Order: {BBOX_FORMAT}"),
    date: str | None = Query(None, description="Exact observation date, YYYY-MM-DD"),
    date_from: str | None = Query(None),
    date_to: str | None = Query(None),
):
    return _handle("lst", lat, lon, bbox, date, date_from, date_to)
