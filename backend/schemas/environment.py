"""Response models for /landcover, /ndvi and /lst (Task 4)."""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field

from backend.schemas.models import FeatureCollection

Status = Literal[
    "ok",
    "nodata",
    "invalid_value",
    "unknown_class",
    "no_features",
    "out_of_coverage",
    "no_data_for_date",
    "no_data_source",
    "error",
]


class LatLon(BaseModel):
    lat: float
    lon: float


class BBoxOut(BaseModel):
    """Echo of the requested bbox (explicit names avoid order confusion)."""

    max_lat: float
    max_lon: float
    min_lat: float
    min_lon: float


class Resolution(BaseModel):
    pixel_size_x: float
    pixel_size_y: float
    crs: str = Field(description="CRS of the stored raster; pixel sizes are in this CRS's units")


class LandcoverClass(BaseModel):
    class_code: Optional[int] = None
    pixel_value: int
    class_name: Optional[str] = None
    description: Optional[str] = None
    color_hex: Optional[str] = None
    source_name: Optional[str] = None
    source_date: Optional[str] = None


class LandcoverPoint(BaseModel):
    mode: Literal["point"] = "point"
    status: Status
    message: Optional[str] = None
    location: LatLon
    landcover: Optional[LandcoverClass] = None
    source_name: Optional[str] = None
    source_date: Optional[str] = None
    resolution: Optional[Resolution] = None


class LandcoverPointResponse(BaseModel):
    success: bool = True
    data: LandcoverPoint


class LandcoverAreaMeta(BaseModel):
    mode: Literal["area"] = "area"
    status: Status
    message: Optional[str] = None
    count: int
    total: int
    limit: int
    offset: int
    bbox: BBoxOut
    class_code: Optional[int] = None
    date_from: Optional[str] = None
    date_to: Optional[str] = None


class LandcoverAreaResponse(BaseModel):
    success: bool = True
    data: FeatureCollection
    meta: LandcoverAreaMeta


class LandcoverClassListResponse(BaseModel):
    success: bool = True
    data: list[LandcoverClass]


class IndexStats(BaseModel):
    mean: Optional[float] = None
    min: Optional[float] = None
    max: Optional[float] = None
    valid_pixel_count: int = 0


class IndexResult(BaseModel):
    index: Literal["ndvi", "lst"]
    mode: Literal["point", "area"]
    status: Status
    message: Optional[str] = None
    location: Optional[LatLon] = None
    bbox: Optional[BBoxOut] = None
    # Point mode: pixel value. Area mode: always null (see "statistics").
    value: Optional[float] = None
    statistics: Optional[IndexStats] = None
    unit: str = Field(description="'dimensionless' for NDVI, 'degC' for LST")
    original_unit: Optional[str] = Field(None, description="Unit stored in the raster (LST: 'K' or 'C')")
    original_value: Optional[float] = None
    valid_range: list[float]
    observation_date: Optional[str] = None
    sources: list[str] = Field(default_factory=list)
    resolution: Optional[Resolution] = None


class IndexResponse(BaseModel):
    success: bool = True
    data: IndexResult
