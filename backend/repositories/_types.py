"""Small value objects shared by services and repositories."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class BBox:
    """Bounding box in EPSG:4326 degrees (internal, normalized order)."""

    min_lon: float
    min_lat: float
    max_lon: float
    max_lat: float

    @property
    def area_deg2(self) -> float:
        return (self.max_lon - self.min_lon) * (self.max_lat - self.min_lat)


@dataclass(frozen=True)
class DateFilter:
    """Inclusive date window. ``start == end`` means an exact date."""

    start: date | None = None
    end: date | None = None

    @property
    def active(self) -> bool:
        return self.start is not None or self.end is not None
