
import json
import math

from typing import Any, Generic, Literal, Optional, TypeVar

from pydantic import BaseModel, Field, model_validator

T = TypeVar("T")




GeometryTypeLayer = Literal[
    "Point",
    "LineString",
    "Polygon",
    "Mixed",
]

GeometryType = Literal[
    "Point",
    "LineString",
    "Polygon",
    "MultiPoint",
    "MultiLineString",
    "MultiPolygon",
]




class Meta(BaseModel):
    count: Optional[int] = None
    total: Optional[int] = None
    limit: Optional[int] = None
    offset: Optional[int] = None


class Success(BaseModel, Generic[T]):
    success: bool = True
    data: T
    meta: Optional[Meta] = None


class ErrorDetail(BaseModel):
    field: str
    issue: str


class ErrorBody(BaseModel):
    code: str
    message: str
    details: list[ErrorDetail] = Field(default_factory=list)


class ErrorResponse(BaseModel):
    success: bool = False
    error: ErrorBody





class Geometry(BaseModel):
    type: GeometryType
    coordinates: Any

    @model_validator(mode="after")
    def validate_coordinates(self):
        coordinates = self.coordinates

        def validate_position(position):
            if not isinstance(position, (list, tuple)):
                raise ValueError("Position must be an array.")

            if len(position) not in (2, 3):
                raise ValueError(
                    "Position must contain two or three numeric coordinates."
                )

            if any(
                isinstance(value, bool) or not isinstance(value, (int, float))
                or not math.isfinite(value)
                for value in position
            ):
                raise ValueError("Position coordinates must be finite numbers.")

            lng, lat = position[0], position[1]

            if (
                isinstance(lng, bool)
                or not isinstance(lng, (int, float))
                or isinstance(lat, bool)
                or not isinstance(lat, (int, float))
            ):
                raise ValueError(
                    "Longitude and latitude must be numbers."
                )

            if not -180 <= lng <= 180:
                raise ValueError(
                    "Longitude must be between -180 and 180."
                )

            if not -90 <= lat <= 90:
                raise ValueError(
                    "Latitude must be between -90 and 90."
                )

        def validate_line(line):
            if not isinstance(line, (list, tuple)) or len(line) < 2:
                raise ValueError(
                    "LineString must contain at least two positions."
                )

            for position in line:
                validate_position(position)

        def validate_ring(ring):
            if not isinstance(ring, (list, tuple)) or len(ring) < 4:
                raise ValueError(
                    "Polygon ring must contain at least four positions."
                )

            for position in ring:
                validate_position(position)

            if list(ring[0]) != list(ring[-1]):
                raise ValueError(
                    "Polygon ring must be closed."
                )

        if self.type == "Point":
            validate_position(coordinates)

        elif self.type == "MultiPoint":
            if not isinstance(coordinates, (list, tuple)) or not coordinates:
                raise ValueError("MultiPoint must not be empty.")

            for position in coordinates:
                validate_position(position)

        elif self.type == "LineString":
            validate_line(coordinates)

        elif self.type == "MultiLineString":
            if not isinstance(coordinates, (list, tuple)) or not coordinates:
                raise ValueError("MultiLineString must not be empty.")

            for line in coordinates:
                validate_line(line)

        elif self.type == "Polygon":
            if not isinstance(coordinates, (list, tuple)) or not coordinates:
                raise ValueError("Polygon must contain at least one ring.")

            for ring in coordinates:
                validate_ring(ring)

        elif self.type == "MultiPolygon":
            if not isinstance(coordinates, (list, tuple)) or not coordinates:
                raise ValueError("MultiPolygon must not be empty.")

            for polygon in coordinates:
                if not isinstance(polygon, (list, tuple)) or not polygon:
                    raise ValueError("Each polygon must contain a ring.")

                for ring in polygon:
                    validate_ring(ring)

        return self


class Feature(BaseModel):
    type: Literal["Feature"] = "Feature"
    id: str
    geometry: Geometry
    properties: dict[str, Any] = Field(default_factory=dict)


class FeatureCollection(BaseModel):
    type: Literal["FeatureCollection"] = "FeatureCollection"
    features: list[Feature]




class Layer(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    geometry_type: GeometryTypeLayer
    srid: Literal[4326] = 4326
    feature_count: int
    created_at: str
    bbox: Optional[list[float]] = None


class LayerCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    geometry_type: GeometryTypeLayer
    srid: Literal[4326] = 4326





def validate_feature_properties(properties):
    if properties is None:
        return
    try:
        size = len(json.dumps(properties, ensure_ascii=False, allow_nan=False).encode("utf-8"))
    except (ValueError, TypeError) as exc:
        raise ValueError("Properties must contain valid JSON values.") from exc
    if size > 10 * 1024:
        raise ValueError("Properties size must not exceed 10 KB.")
    for key, maximum in (("name", 200), ("category", 50)):
        value = properties.get(key)
        if value is not None:
            if not isinstance(value, str):
                raise ValueError(f"properties.{key} must be a string.")
            if len(value) > maximum:
                raise ValueError(f"properties.{key} must not exceed {maximum} characters.")


class FeatureCreate(BaseModel):
    type: Literal["Feature"]
    geometry: Geometry
    properties: Optional[dict[str, Any]] = None

    @model_validator(mode="after")
    def validate_properties(self):
        validate_feature_properties(self.properties)
        return self



class FeatureUpdate(BaseModel):
    geometry: Optional[Geometry] = None
    properties: Optional[dict[str, Any]] = None

    @model_validator(mode="after")
    def validate_update_fields(self):
        fields_set = self.model_fields_set

        if not fields_set:
            raise ValueError(
                "At least one of geometry or properties must be provided."
            )

        if "geometry" in fields_set and self.geometry is None:
            raise ValueError(
                "geometry cannot be null."
            )

        if "properties" in fields_set and self.properties is None:
            raise ValueError(
                "properties cannot be null."
            )

        validate_feature_properties(self.properties)
        return self



class WithinBody(BaseModel):
    geometry: Geometry

    @model_validator(mode="after")
    def validate_area(self):
        if self.geometry.type not in ("Polygon", "MultiPolygon"):
            raise ValueError("Within requires a Polygon or MultiPolygon.")
        return self

    layer_id: Optional[int] = Field(None, gt=0)
    limit: int = Field(100, ge=1, le=1000)
    offset: int = Field(0, ge=0)


class IntersectsBody(BaseModel):
    geometry: Geometry
    layer_id: Optional[int] = Field(None, gt=0)
    limit: int = Field(100, ge=1, le=1000)
    offset: int = Field(0, ge=0)

class BufferBody(BaseModel):
    geometry: Geometry
    distance: float = Field(
        ...,
        gt=0,
        le=100000,
        description="Buffer distance in meters",
    )
    segments: int = Field(8, ge=4, le=64)


class Health(BaseModel):
    status: str
    database: str
    version: str
    timestamp: str


class Deleted(BaseModel):
    id: str
    deleted: bool


class DeletedLayer(Deleted):
    deleted_features: int

class Distance(BaseModel):
    distance_m: float
    distance_km: float
    method: Literal["haversine", "geography"]


class BufferProperties(BaseModel):
    distance_m: float = Field(..., gt=0)
    area_m2: float = Field(..., ge=0)


class BufferFeature(BaseModel):
    type: Literal["Feature"] = "Feature"
    geometry: Geometry
    properties: BufferProperties
