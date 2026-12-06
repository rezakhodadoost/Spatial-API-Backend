"""Business logic for the /landcover endpoints."""

from __future__ import annotations

from backend import geojson
from backend.api_errors import ValidationFailedError
from backend.repositories import raster_landcover_repository as repo
from backend.repositories._types import BBox, DateFilter
from backend.services.filters import PAGE_DEFAULT_LIMIT, parse_bbox  # noqa: F401  (re-export)

from config.settings import get_settings

MESSAGES = {
    "ok": None,
    "nodata": "The pixel at this location is NoData.",
    "unknown_class": "The pixel value is not defined in the classification table.",
    "out_of_coverage": "The location is outside the land-cover raster coverage.",
    "no_data_for_date": "Land-cover data exists here, but none matches the requested date filter.",
    "no_data_source": "No land-cover raster has been loaded into the database yet.",
    "no_features": "No land-cover pixels matched the filters inside this bbox.",
}


def _iso(d) -> str | None:
    return d.isoformat() if d is not None else None


def _class_payload(pixel_value: int, cls: dict | None, source_name, source_date) -> dict:
    return {
        "class_code": cls["class_code"] if cls else None,
        "pixel_value": pixel_value,
        "class_name": cls["class_name"] if cls else None,
        "description": cls["description"] if cls else None,
        "color_hex": cls["color_hex"] if cls else None,
        "source_name": source_name,
        "source_date": _iso(source_date),
    }


def list_classes() -> list[dict]:
    return [
        {**c, "source_date": _iso(c["source_date"])} for c in repo.list_classes()
    ]


def get_point(lat: float, lon: float, flt: DateFilter | None = None) -> dict:
    """Class of the pixel containing the point (a pixel value, not an area summary)."""
    res = repo.lookup_point(lat, lon, flt)
    state = res["state"]
    out: dict = {"mode": "point", "status": state, "location": {"lat": lat, "lon": lon}, "landcover": None,
                 "source_name": None, "source_date": None, "resolution": None}

    if state in (repo.STATE_OK, repo.STATE_NODATA):
        out["source_name"] = res["source_name"]
        out["source_date"] = _iso(res["source_date"])
        out["resolution"] = {"pixel_size_x": res["pixel_size_x"], "pixel_size_y": res["pixel_size_y"], "crs": res["crs"]}

    if state == repo.STATE_OK:
        cls = repo.classes_by_pixel_value().get(res["pixel_value"])
        out["landcover"] = _class_payload(res["pixel_value"], cls, res["source_name"], res["source_date"])
        if cls is None:
            out["status"] = state = "unknown_class"

    out["message"] = MESSAGES.get(state)
    return out


def get_features(
    bbox: BBox,
    class_code: int | None,
    flt: DateFilter | None,
    limit: int | None,
    offset: int | None,
) -> dict:
    """GeoJSON FeatureCollection of land-cover polygons inside ``bbox``.

    Filters are applied in this order: bbox (spatial) -> date (tile selection)
    -> class (pixel value) -> pagination.
    """
    s = get_settings()
    limit = PAGE_DEFAULT_LIMIT if limit is None else limit
    offset = 0 if offset is None else offset

    if bbox.area_deg2 > s.landcover_max_bbox_deg2:
        from backend.api_errors import BBoxTooLargeError

        raise BBoxTooLargeError(
            "bbox is too large for this endpoint.",
            [{"field": "bbox", "issue": f"area must not exceed {s.landcover_max_bbox_deg2} square degrees"}],
        )

    pixel_value = None
    if class_code is not None:
        cls = repo.get_class_by_code(class_code)
        if cls is None:
            raise ValidationFailedError("class", f"class code {class_code} is not defined in the classification table")
        pixel_value = cls["pixel_value"]

    res = repo.list_polygons(bbox, pixel_value, flt, limit, offset)

    features = []
    for r in res["rows"]:
        features.append(
            geojson.make_feature(
                r["feature_id"],
                r["geometry"],
                {
                    "class_code": r["class_code"],
                    "pixel_value": r["pixel_value"],
                    "class_name": r["class_name"],
                    "description": r["description"],
                    "color_hex": r["color_hex"],
                    "source_name": r["source_name"],
                    "source_date": _iso(r["source_date"]),
                },
            )
        )

    state = res["state"]
    return {
        "feature_collection": geojson.make_feature_collection(features),
        "meta": {
            "mode": "area",
            "status": state,
            "message": MESSAGES.get(state),
            "count": len(features),
            "total": res["total"],
            "limit": limit,
            "offset": offset,
            "bbox": {"max_lat": bbox.max_lat, "max_lon": bbox.max_lon, "min_lat": bbox.min_lat, "min_lon": bbox.min_lon},
            "class_code": class_code,
            "date_from": _iso(flt.start) if flt else None,
            "date_to": _iso(flt.end) if flt else None,
        },
    }
