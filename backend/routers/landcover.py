"""GET /api/v1/landcover and /api/v1/landcover/classes."""

from typing import Union

from fastapi import APIRouter, Query

from backend.schemas.environment import (
    LandcoverAreaResponse,
    LandcoverClassListResponse,
    LandcoverPointResponse,
)
from backend.schemas.models import ErrorResponse
from backend.services import landcover_service
from backend.services.filters import (
    BBOX_FORMAT,
    PAGE_DEFAULT_LIMIT,
    PAGE_MAX_LIMIT,
    build_date_filter,
    parse_bbox,
    resolve_mode,
)

from backend.api_errors import ValidationFailedError

router = APIRouter(prefix="/api/v1/landcover", tags=["Land cover"])

_ERRORS = {
    400: {"model": ErrorResponse, "description": "Invalid or too large bbox"},
    422: {"model": ErrorResponse, "description": "Invalid parameters"},
    503: {"model": ErrorResponse, "description": "Database unavailable"},
}


@router.get(
    "/classes",
    response_model=LandcoverClassListResponse,
    summary="Land-cover classification table",
    responses={503: _ERRORS[503]},
)
def list_classes():
    return {"data": landcover_service.list_classes()}


@router.get(
    "",
    response_model=Union[LandcoverPointResponse, LandcoverAreaResponse],
    summary="Land cover at a point (lat+lon) or inside a bbox",
    description=(
        "Point mode: `lat` and `lon` (EPSG:4326) return the class of the pixel containing the point. "
        f"Area mode: `bbox` (`{BBOX_FORMAT}`) returns a GeoJSON FeatureCollection of polygons "
        "([lon, lat] order, EPSG:4326), filterable by `class` and `date`/`date_from`/`date_to` "
        "and paginated with `limit`/`offset`."
    ),
    responses=_ERRORS,
)
def get_landcover(
    lat: float | None = Query(None, ge=-90, le=90, description="Latitude, EPSG:4326"),
    lon: float | None = Query(None, ge=-180, le=180, description="Longitude, EPSG:4326"),
    bbox: str | None = Query(None, description=f"Area mode only. Order: {BBOX_FORMAT}"),
    class_code: int | None = Query(None, alias="class", ge=0, description="Land-cover class code (area mode only)"),
    date: str | None = Query(None, description="Exact data date, YYYY-MM-DD"),
    date_from: str | None = Query(None, description="Window start (inclusive), YYYY-MM-DD"),
    date_to: str | None = Query(None, description="Window end (inclusive), YYYY-MM-DD"),
    limit: int | None = Query(None, ge=1, le=PAGE_MAX_LIMIT, description=f"Area mode. Default {PAGE_DEFAULT_LIMIT}, max {PAGE_MAX_LIMIT}"),
    offset: int | None = Query(None, ge=0, description="Area mode. Default 0"),
):
    mode = resolve_mode(lat, lon, bbox)
    flt = build_date_filter(date, date_from, date_to)

    if mode == "point":
        for name, value in (("class", class_code), ("limit", limit), ("offset", offset)):
            if value is not None:
                raise ValidationFailedError(name, "is only supported together with bbox")
        return {"data": landcover_service.get_point(lat, lon, flt)}

    box = parse_bbox(bbox)
    result = landcover_service.get_features(box, class_code, flt, limit, offset)
    return {"data": result["feature_collection"], "meta": result["meta"]}
