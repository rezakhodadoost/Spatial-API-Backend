from datetime import datetime, timezone
from typing import Any, Generic, Literal, Optional, TypeVar

from fastapi import FastAPI, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, model_validator

app = FastAPI(title="Spatial API (Stub)", version="1.0.0")
P = "/api/v1"
T = TypeVar("T")

# ----------------------------- Models
GeometryTypeLayer = Literal["Point", "LineString", "Polygon", "Mixed"]
GeometryType = Literal["Point", "LineString", "Polygon", "MultiPoint", "MultiLineString", "MultiPolygon"]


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
    coordinates: Any  # ساختار مختصات در Stub به‌صورت Any است.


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


class Feature(BaseModel):
    type: Literal["Feature"] = "Feature"
    id: str
    geometry: Geometry
    properties: dict[str, Any] = Field(default_factory=dict)


class FeatureCollection(BaseModel):
    type: Literal["FeatureCollection"] = "FeatureCollection"
    features: list[Feature]


class FeatureCreate(BaseModel):
    type: Literal["Feature"]
    geometry: Geometry
    properties: Optional[dict[str, Any]] = None


class FeatureUpdate(BaseModel):
    geometry: Optional[Geometry] = None
    properties: Optional[dict[str, Any]] = None

    @model_validator(mode="after")
    def require_geometry_or_properties(self):
        if self.geometry is None and self.properties is None:
            raise ValueError("حداقل یکی از geometry یا properties باید ارسال شود.")
        return self


class WithinBody(BaseModel):
    geometry: Geometry
    layer_id: Optional[str] = None
    limit: int = Field(100, ge=1, le=1000)
    offset: int = Field(0, ge=0)


class IntersectsBody(BaseModel):
    geometry: Geometry
    layer_id: Optional[str] = None
    limit: int = Field(100, ge=1, le=1000)
    offset: int = Field(0, ge=0)


class BufferBody(BaseModel):
    geometry: Geometry
    distance: float = Field(..., gt=0, le=100000, description="متر")
    segments: int = Field(8, ge=4, le=64)


class Health(BaseModel):
    status: str
    database: str
    version: str
    timestamp: str


class Deleted(BaseModel):
    id: str
    deleted: bool
    deleted_features: Optional[int] = None


class Distance(BaseModel):
    distance_m: float
    distance_km: float
    method: Literal["haversine", "geography"]


class BufferFeature(BaseModel):
    type: Literal["Feature"] = "Feature"
    geometry: Geometry
    properties: dict[str, Any]


# ----------------------------- Error handling
def error_payload(code: str, message: str, details: Optional[list[dict]] = None):
    return {"success": False, "error": {"code": code, "message": message, "details": details or []}}


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    details = []
    for err in exc.errors():
        loc = err.get("loc", ())
        field = ".".join(str(x) for x in loc if x not in ("body", "query", "path")) or "request"
        details.append({"field": field, "issue": err.get("msg", "مقدار نامعتبر")})
    return JSONResponse(status_code=422, content=error_payload(
        "VALIDATION_ERROR", "پارامترهای درخواست نامعتبر هستند.", details
    ))


@app.exception_handler(404)
async def not_found_handler(request: Request, exc):
    return JSONResponse(status_code=404, content=error_payload("NOT_FOUND", "مسیر یا منبع موردنظر یافت نشد."))


# ----------------------------- Mock data
LAYER = {
    "id": "l_01", "name": "Hospitals", "description": "نمونه", "geometry_type": "Point",
    "srid": 4326, "feature_count": 1, "created_at": "2025-01-01T10:00:00Z",
}
FEATURE = {
    "type": "Feature", "id": "f_1001",
    "geometry": {"type": "Point", "coordinates": [51.389, 35.6892]},
    "properties": {"layer_id": "l_01", "name": "نمونه", "category": "hospital",
                   "created_at": "2025-01-01T10:00:00Z", "updated_at": "2025-01-01T10:00:00Z"},
}
FC = {"type": "FeatureCollection", "features": [FEATURE]}
ERR = {400: {"model": ErrorResponse}, 404: {"model": ErrorResponse}, 422: {"model": ErrorResponse}}
ERR_404 = {404: {"model": ErrorResponse}, 422: {"model": ErrorResponse}}


def make_meta(count: int, total: int, limit: int, offset: int):
    return {"count": count, "total": total, "limit": limit, "offset": offset}


# ----------------------------- Health
@app.get(f"{P}/health", response_model=Success[Health], tags=["Health"])
def health():
    return {"data": {"status": "ok", "database": "connected", "version": app.version,
                     "timestamp": datetime.now(timezone.utc).isoformat()}}


# ----------------------------- Layers
@app.get(f"{P}/layers", response_model=Success[list[Layer]], tags=["Layers"])
def list_layers(limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0),
                geometry_type: Optional[GeometryTypeLayer] = None):
    items = [LAYER] if offset == 0 and (geometry_type is None or geometry_type == LAYER["geometry_type"]) else []
    return {"data": items, "meta": make_meta(len(items), 1, limit, offset)}


@app.get(f"{P}/layers/{{layer_id}}", response_model=Success[Layer], tags=["Layers"], responses=ERR_404)
def get_layer(layer_id: str):
    if layer_id != LAYER["id"]:
        return JSONResponse(status_code=404, content=error_payload("NOT_FOUND", "لایه یافت نشد."))
    return {"data": {**LAYER, "bbox": [51.3, 35.6, 51.5, 35.8]}}


@app.post(f"{P}/layers", response_model=Success[Layer], status_code=201, tags=["Layers"],
          responses={409: {"model": ErrorResponse}, **ERR})
def create_layer(body: LayerCreate):
    return {"data": {"id": "l_mock", "name": body.name, "description": body.description,
                     "geometry_type": body.geometry_type, "srid": 4326, "feature_count": 0,
                     "created_at": datetime.now(timezone.utc).isoformat()}}


@app.delete(f"{P}/layers/{{layer_id}}", response_model=Success[Deleted], tags=["Layers"], responses=ERR_404)
def delete_layer(layer_id: str):
    if layer_id != LAYER["id"]:
        return JSONResponse(status_code=404, content=error_payload("NOT_FOUND", "لایه یافت نشد."))
    return {"data": {"id": layer_id, "deleted": True, "deleted_features": LAYER["feature_count"]}}


# ----------------------------- Features
@app.get(f"{P}/layers/{{layer_id}}/features", response_model=Success[FeatureCollection],
         tags=["Features"], responses=ERR)
def list_features(layer_id: str, bbox: Optional[str] = Query(None, description="minLng,minLat,maxLng,maxLat"),
                  category: Optional[str] = None, limit: int = Query(100, ge=1, le=1000),
                  offset: int = Query(0, ge=0)):
    if layer_id != LAYER["id"]:
        return JSONResponse(status_code=404, content=error_payload("NOT_FOUND", "لایه یافت نشد."))
    if bbox is not None:
        try:
            vals = [float(v.strip()) for v in bbox.split(",")]
            if len(vals) != 4:
                raise ValueError
            min_lng, min_lat, max_lng, max_lat = vals
            if not (-180 <= min_lng <= 180 and -180 <= max_lng <= 180 and
                    -90 <= min_lat <= 90 and -90 <= max_lat <= 90 and
                    min_lng <= max_lng and min_lat <= max_lat):
                raise ValueError
        except ValueError:
            return JSONResponse(status_code=400, content=error_payload(
                "INVALID_BBOX", "فرمت bbox نامعتبر است.",
                [{"field": "bbox", "issue": "expected minLng,minLat,maxLng,maxLat"}]))
    item = FEATURE if category is None or category == FEATURE["properties"]["category"] else None
    items = [item] if item and offset == 0 else []
    return {"data": {"type": "FeatureCollection", "features": items},
            "meta": make_meta(len(items), 1 if item else 0, limit, offset)}


@app.get(f"{P}/layers/{{layer_id}}/features/{{feature_id}}", response_model=Success[Feature],
         tags=["Features"], responses=ERR_404)
def get_feature(layer_id: str, feature_id: str):
    if layer_id != LAYER["id"] or feature_id != FEATURE["id"]:
        return JSONResponse(status_code=404, content=error_payload("NOT_FOUND", "Feature یا Layer یافت نشد."))
    return {"data": FEATURE}


@app.post(f"{P}/layers/{{layer_id}}/features", response_model=Success[Feature], status_code=201,
          tags=["Features"], responses={413: {"model": ErrorResponse}, **ERR})
def create_feature(layer_id: str, body: FeatureCreate):
    if layer_id != LAYER["id"]:
        return JSONResponse(status_code=404, content=error_payload("NOT_FOUND", "لایه یافت نشد."))
    return {"data": FEATURE}  # Mock؛ ذخیره واقعی انجام نمی‌شود.


@app.put(f"{P}/layers/{{layer_id}}/features/{{feature_id}}", response_model=Success[Feature],
         tags=["Features"], responses=ERR_404)
def update_feature(layer_id: str, feature_id: str, body: FeatureUpdate):
    if layer_id != LAYER["id"] or feature_id != FEATURE["id"]:
        return JSONResponse(status_code=404, content=error_payload("NOT_FOUND", "Feature یا Layer یافت نشد."))
    return {"data": FEATURE}  # Mock؛ تغییر واقعی انجام نمی‌شود.


@app.delete(f"{P}/layers/{{layer_id}}/features/{{feature_id}}", response_model=Success[Deleted],
            tags=["Features"], responses=ERR_404)
def delete_feature(layer_id: str, feature_id: str):
    if layer_id != LAYER["id"] or feature_id != FEATURE["id"]:
        return JSONResponse(status_code=404, content=error_payload("NOT_FOUND", "Feature یا Layer یافت نشد."))
    return {"data": {"id": feature_id, "deleted": True}}


# ----------------------------- Spatial
@app.get(f"{P}/spatial/nearby", response_model=Success[FeatureCollection], tags=["Spatial"], responses=ERR_404)
def nearby(lat: float = Query(..., ge=-90, le=90), lng: float = Query(..., ge=-180, le=180),
           radius: float = Query(..., gt=0, le=50000, description="متر"),
           layer_id: Optional[str] = None, category: Optional[str] = None,
           limit: int = Query(50, ge=1, le=500), offset: int = Query(0, ge=0)):
    if layer_id is not None and layer_id != LAYER["id"]:
        return JSONResponse(status_code=404, content=error_payload("NOT_FOUND", "لایه یافت نشد."))
    item = FEATURE if category is None or category == FEATURE["properties"]["category"] else None
    items = [item] if item and offset == 0 else []
    return {"data": {"type": "FeatureCollection", "features": items},
            "meta": make_meta(len(items), 1 if item else 0, limit, offset)}


@app.get(f"{P}/spatial/nearest", response_model=Success[FeatureCollection], tags=["Spatial"], responses=ERR_404)
def nearest(lat: float = Query(..., ge=-90, le=90), lng: float = Query(..., ge=-180, le=180),
            layer_id: Optional[str] = None, k: int = Query(1, ge=1, le=50)):
    if layer_id is not None and layer_id != LAYER["id"]:
        return JSONResponse(status_code=404, content=error_payload("NOT_FOUND", "لایه یافت نشد."))
    return {"data": FC, "meta": {"count": 1}}


@app.post(f"{P}/spatial/within", response_model=Success[FeatureCollection], tags=["Spatial"],
          responses={413: {"model": ErrorResponse}, **ERR})
def within(body: WithinBody):
    if body.layer_id is not None and body.layer_id != LAYER["id"]:
        return JSONResponse(status_code=404, content=error_payload("NOT_FOUND", "لایه یافت نشد."))
    items = FC["features"][:body.limit] if body.offset == 0 else []
    return {"data": {"type": "FeatureCollection", "features": items},
            "meta": make_meta(len(items), 1, body.limit, body.offset)}


@app.post(f"{P}/spatial/intersects", response_model=Success[FeatureCollection], tags=["Spatial"], responses=ERR_404)
def intersects(body: IntersectsBody):
    if body.layer_id is not None and body.layer_id != LAYER["id"]:
        return JSONResponse(status_code=404, content=error_payload("NOT_FOUND", "لایه یافت نشد."))
    items = FC["features"][:body.limit] if body.offset == 0 else []
    return {"data": {"type": "FeatureCollection", "features": items},
            "meta": make_meta(len(items), 1, body.limit, body.offset)}


@app.get(f"{P}/spatial/distance", response_model=Success[Distance], tags=["Spatial"])
def distance(from_lat: float = Query(..., ge=-90, le=90), from_lng: float = Query(..., ge=-180, le=180),
             to_lat: float = Query(..., ge=-90, le=90), to_lng: float = Query(..., ge=-180, le=180)):
    return {"data": {"distance_m": 1234.5, "distance_km": 1.235, "method": "geography"}}  # Mock


@app.post(f"{P}/spatial/buffer", response_model=Success[BufferFeature], tags=["Spatial"], responses=ERR)
def buffer(body: BufferBody):
    return {"data": {"type": "Feature",
                     "geometry": {"type": "Polygon", "coordinates": [[
                         [51.38, 35.68], [51.40, 35.68], [51.40, 35.70],
                         [51.38, 35.70], [51.38, 35.68]]]},
                     "properties": {"distance_m": body.distance, "area_m2": 3141592.65}}}
