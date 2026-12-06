"""Parsing and validation of the shared Task 4 filters: bbox, date, pagination."""

from __future__ import annotations

import math
import re
from datetime import date

from backend.api_errors import BBoxTooLargeError, InvalidBBoxError, ValidationFailedError
from backend.repositories._types import BBox, DateFilter

PAGE_DEFAULT_LIMIT = 100
PAGE_MAX_LIMIT = 1000

_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

BBOX_FORMAT = "maxLat,maxLon,minLat,minLon"


def parse_bbox(value: str, max_area_deg2: float | None = None) -> BBox:
    """Parse ``bbox`` in the order required by Task 4: ``maxLat,maxLon,minLat,minLon``.

    NOTE: the existing /layers/{id}/features endpoint uses a different order
    (minLng,minLat,maxLng,maxLat). Keeping this order in ONE function makes it
    trivial to change if the team decides to unify them.
    """
    detail = [{"field": "bbox", "issue": f"expected {BBOX_FORMAT}"}]
    parts = [p.strip() for p in (value or "").split(",")]
    if len(parts) != 4:
        raise InvalidBBoxError("bbox format is invalid.", detail)
    try:
        max_lat, max_lon, min_lat, min_lon = (float(p) for p in parts)
    except ValueError:
        raise InvalidBBoxError("bbox format is invalid.", detail) from None
    if not all(math.isfinite(v) for v in (max_lat, max_lon, min_lat, min_lon)):
        raise InvalidBBoxError("bbox format is invalid.", detail)
    if not (-90 <= min_lat <= 90 and -90 <= max_lat <= 90 and -180 <= min_lon <= 180 and -180 <= max_lon <= 180):
        raise InvalidBBoxError(
            "bbox is out of range.",
            [{"field": "bbox", "issue": "lat must be in [-90, 90] and lon in [-180, 180]"}],
        )
    if not (max_lat > min_lat and max_lon > min_lon):
        raise InvalidBBoxError(
            "bbox is empty or reversed.",
            [{"field": "bbox", "issue": f"need max > min for both lat and lon ({BBOX_FORMAT})"}],
        )
    box = BBox(min_lon=min_lon, min_lat=min_lat, max_lon=max_lon, max_lat=max_lat)
    if max_area_deg2 is not None and box.area_deg2 > max_area_deg2:
        raise BBoxTooLargeError(
            "bbox is too large for this endpoint.",
            [{"field": "bbox", "issue": f"area must not exceed {max_area_deg2} square degrees"}],
        )
    return box


def _parse_date(field: str, value: str) -> date:
    if not _DATE_RE.match(value):
        raise ValidationFailedError(field, "must be a date in YYYY-MM-DD format")
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise ValidationFailedError(field, "is not a valid calendar date") from None


def build_date_filter(
    date_exact: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
) -> DateFilter:
    """``date`` (exact day) is mutually exclusive with ``date_from``/``date_to`` (inclusive window)."""
    if date_exact is not None and (date_from is not None or date_to is not None):
        raise ValidationFailedError("date", "cannot be combined with date_from/date_to")
    if date_exact is not None:
        d = _parse_date("date", date_exact)
        return DateFilter(d, d)
    start = _parse_date("date_from", date_from) if date_from is not None else None
    end = _parse_date("date_to", date_to) if date_to is not None else None
    if start and end and start > end:
        raise ValidationFailedError("date_from", "must not be later than date_to")
    return DateFilter(start, end)


def resolve_mode(lat, lon, bbox) -> str:
    """Return 'point' or 'area'; raise a 422 when the combination is not valid."""
    if (lat is None) != (lon is None):
        missing = "lon" if lon is None else "lat"
        raise ValidationFailedError(missing, "is required together with lat/lon")
    if lat is not None and bbox is not None:
        raise ValidationFailedError("bbox", "cannot be combined with lat/lon; use one or the other")
    if lat is None and bbox is None:
        raise ValidationFailedError("lat", "provide either lat and lon, or bbox")
    return "point" if lat is not None else "area"
