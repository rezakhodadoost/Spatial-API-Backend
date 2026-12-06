"""Business logic for NDVI and LST (+ the combined block used by /context)."""

from __future__ import annotations

from backend.api_errors import BBoxTooLargeError
from backend.db import DatabaseError
from backend.repositories import raster_index_repository as repo
from backend.repositories._types import BBox, DateFilter
from backend.services import landcover_service

from config.settings import get_settings

UNITS = {"ndvi": "dimensionless", "lst": "degC"}
DECIMALS = {"ndvi": 4, "lst": 2}

MESSAGES = {
    "ok": None,
    "nodata": "The pixel(s) at this location are NoData (for example cloud-masked).",
    "invalid_value": "The pixel value is outside the physically valid range and was rejected.",
    "out_of_coverage": "The location is outside the raster coverage.",
    "no_data_for_date": "Data exists here, but none matches the requested date filter.",
    "no_data_source": "No raster for this index has been loaded into the database yet.",
}


def _round(kind: str, v):
    return None if v is None else round(float(v), DECIMALS[kind])


def _base(kind: str, mode: str, status: str) -> dict:
    cfg = repo.KINDS[kind]
    return {
        "index": kind,
        "mode": mode,
        "status": status,
        "message": MESSAGES.get(status),
        "location": None,
        "bbox": None,
        "value": None,
        "statistics": None,
        "unit": UNITS[kind],
        "original_unit": None,
        "original_value": None,
        "valid_range": [cfg["lo"], cfg["hi"]],
        "observation_date": None,
        "sources": [],
        "resolution": None,
    }


def get_point(kind: str, lat: float, lon: float, flt: DateFilter | None = None) -> dict:
    res = repo.lookup_point(kind, lat, lon, flt)
    out = _base(kind, "point", res["state"])
    out["location"] = {"lat": lat, "lon": lon}
    if "observation_date" in res:
        out["observation_date"] = res["observation_date"].isoformat()
        out["sources"] = [res["source_name"]]
        out["original_unit"] = res["original_unit"]
        out["resolution"] = {
            "pixel_size_x": res["pixel_size_x"], "pixel_size_y": res["pixel_size_y"], "crs": res["crs"],
        }
    if res["state"] == repo.STATE_OK:
        out["value"] = _round(kind, res["value"])
        out["original_value"] = _round(kind, res.get("original_value"))
    return out


def get_area(kind: str, bbox: BBox, flt: DateFilter | None = None) -> dict:
    s = get_settings()
    if bbox.area_deg2 > s.index_max_bbox_deg2:
        raise BBoxTooLargeError(
            "bbox is too large for this endpoint.",
            [{"field": "bbox", "issue": f"area must not exceed {s.index_max_bbox_deg2} square degrees"}],
        )
    res = repo.bbox_statistics(kind, bbox, flt)
    out = _base(kind, "area", res["state"])
    out["bbox"] = {"max_lat": bbox.max_lat, "max_lon": bbox.max_lon, "min_lat": bbox.min_lat, "min_lon": bbox.min_lon}
    if "observation_date" in res:
        out["observation_date"] = res["observation_date"].isoformat()
        out["sources"] = res["source_names"]
        out["original_unit"] = res["original_unit"]
    if res["state"] in (repo.STATE_OK, repo.STATE_NODATA) and "valid_pixel_count" in res:
        out["statistics"] = {
            "mean": _round(kind, res.get("mean")),
            "min": _round(kind, res.get("min")),
            "max": _round(kind, res.get("max")),
            "valid_pixel_count": res["valid_pixel_count"],
        }
    return out


def get_environment_at_point(lat: float, lon: float, flt: DateFilter | None = None) -> dict:
    """Landcover + NDVI + LST blocks for ``/context`` (same shape as the endpoints).

    A failure in one block never breaks the others: that block gets
    ``status = "error"`` so /context can still answer with partial information.
    """
    def safe(fn, fallback):
        try:
            return fn()
        except DatabaseError:
            fallback["status"] = "error"
            fallback["message"] = "This part of the information is temporarily unavailable."
            return fallback

    return {
        "landcover": safe(
            lambda: landcover_service.get_point(lat, lon, flt),
            {"mode": "point", "status": "error", "location": {"lat": lat, "lon": lon}, "landcover": None},
        ),
        "ndvi": safe(lambda: get_point("ndvi", lat, lon, flt), _base("ndvi", "point", "error")),
        "lst": safe(lambda: get_point("lst", lat, lon, flt), _base("lst", "point", "error")),
    }
