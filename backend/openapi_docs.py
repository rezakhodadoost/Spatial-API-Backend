"""Enrich generated OpenAPI without changing runtime response serialization."""

from backend.schemas.models import ErrorResponse

P = "/api/v1"
OPS = {
    ("get", "/health"): ("Service health", "Returns application status and database connection state."),
    ("get", "/ready"): ("PostGIS readiness", "Checks PostGIS and required tables. Returns 503 until ready."),
    ("get", "/layers"): ("List layers", "List spatial layers with geometry type filter and bounded pagination."),
    ("post", "/layers"): ("Create layer", "Create a persistent spatial layer with SRID 4326 and a unique name."),
    ("get", "/layers/{layer_id}"): ("Get layer", "Retrieve layer metadata, extent and feature count by positive numeric ID."),
    ("delete", "/layers/{layer_id}"): ("Delete layer", "Delete the layer and its dependent features."),
    ("get", "/layers/{layer_id}/features"): ("List features", "Filter by bounding box, category, class or layer source date. Optional simplify_tolerance in degrees affects only returned geometry, not filtering or counts."),
    ("post", "/layers/{layer_id}/features"): ("Create feature", "Store validated WGS84 GeoJSON in a compatible layer."),
    ("get", "/layers/{layer_id}/features/{feature_id}"): ("Get feature", "Retrieve a feature belonging to the specified layer."),
    ("put", "/layers/{layer_id}/features/{feature_id}"): ("Update feature", "Update geometry and/or properties without changing the feature ID."),
    ("delete", "/layers/{layer_id}/features/{feature_id}"): ("Delete feature", "Delete a feature belonging to the specified layer."),
    ("get", "/spatial/nearby"): ("Nearby features", "PostGIS geography radius search in meters, sorted by distance and ID."),
    ("get", "/spatial/nearest"): ("Nearest features", "Return up to k nearest features, ordered by exact geography distance and ID."),
    ("post", "/spatial/within"): ("Features within area", "Return features within the supplied Polygon or MultiPolygon."),
    ("post", "/spatial/intersects"): ("Intersecting features", "Return features intersecting the supplied GeoJSON geometry."),
    ("get", "/spatial/distance"): ("Geodesic distance", "Compute distance between two WGS84 locations in meters and kilometers."),
    ("post", "/spatial/buffer"): ("Buffer geometry", "Create a buffer of the supplied geometry using distance in meters."),
    ("get", "/neighborhoods"): ("List neighborhoods", "Return paginated Tehran neighborhoods with optional WGS84 bbox."),
    ("get", "/neighborhoods/{neighborhood_id}"): ("Get neighborhood", "Return a single GeoJSON neighborhood feature by numeric ID."),
    ("get", "/services"): ("List urban services", "Return paginated OSM services filtered by category or bounding box."),
    ("get", "/services/{service_id}"): ("Get urban service", "Return a single GeoJSON service feature by numeric ID."),
    ("get", "/rasters/{filename}/metadata"): ("Raster metadata", "Read dimensions, bounds, CRS, resolution and band metadata of a processed GeoTIFF."),
    ("get", "/rasters/{filename}/download"): ("Download raster", "Download a processed GeoTIFF by filename. Only files within the configured directory are allowed."),
    ("get", "/ndvi/at-point"): ("NDVI at point", "Sample the configured NDVI raster at WGS84 coordinates."),
    ("get", "/ndvi/statistics"): ("NDVI statistics", "Summarize valid NDVI pixels; successful results use the configured raster cache TTL."),
    ("get", "/lst/at-point"): ("LST at point", "Sample land surface temperature in Celsius at a WGS84 coordinate."),
    ("get", "/lst/statistics"): ("LST statistics", "Summarize valid LST pixels; successful results use the configured raster cache TTL."),
    ("get", "/landcover/at-point"): ("Land cover at point", "Read the class code and class name at WGS84 coordinates."),
    ("get", "/landcover/statistics"): ("Land cover statistics", "Summarize class counts, percentages and geodesic areas; results are cached by file version."),
    ("get", "/models"): ("Published model catalog", "List available precomputed versions and dates; synthetic examples are explicitly identified and disabled by default."),
    ("post", "/predict"): ("Retrieve precomputed GeoAI prediction", "Return an exact published spatial cell for the requested task, version and date; no on-the-fly model is implied."),
    ("get", "/context"): ("Spatial context", "Return neighborhood, nearby services and available raster values; missing raster results are marked unavailable."),
}

POINT = {"type": "Point", "coordinates": [51.389, 35.6892]}
POLYGON = {"type": "Polygon", "coordinates": [[[51.3,35.6],[51.5,35.6],[51.5,35.8],[51.3,35.6]]]}
REQUEST_EXAMPLES = {
    "/layers": {"name": "parks", "geometry_type": "Point", "srid": 4326},
    "/layers/{layer_id}/features": {"type": "Feature", "geometry": POINT, "properties": {"category": "park"}},
    "/layers/{layer_id}/features/{feature_id}": {"properties": {"name": "Updated park"}},
    "/spatial/within": {"geometry": POLYGON, "limit": 100, "offset": 0},
    "/spatial/intersects": {"geometry": POLYGON},
    "/spatial/buffer": {"geometry": POINT, "distance": 500},
    "/predict": {"lat": 35.7, "lon": 51.4, "task": "flood_risk", "model_version": "v1.0.0", "target_date": "2025-03-21"},
}

PARAMS = {
    "bbox": "minLon,minLat,maxLon,maxLat in WGS84 degrees.",
    "lat": "Latitude in WGS84 degrees.", "lon": "Longitude in WGS84 degrees.",
    "lng": "Longitude in WGS84 degrees.",
    "from_lat": "Origin latitude.", "from_lng": "Origin longitude.",
    "to_lat": "Destination latitude.", "to_lng": "Destination longitude.",
    "limit": "Maximum number of returned items.", "offset": "Items to skip before returning a page.",
    "radius": "Search radius in meters.", "k": "Maximum number of nearest features.",
    "filename": "Processed filename ending in .tif or .tiff.",
    "category": "Exact category filter.", "class": "Exact properties.fclass filter.",
    "date": "Layer source date (YYYY-MM-DD).",
}
ERROR_EXAMPLE = {"success": False, "error": {"code": "VALIDATION_ERROR", "message": "Request parameters are invalid.", "details": [{"field": "lat", "issue": "Invalid value."}]}}

def obj(properties, required=()):
    return {"type": "object", "properties": properties, "required": list(required)}

STR = {"type": "string"}
NUM = {"type": "number"}
INT = {"type": "integer"}
BOOL = {"type": "boolean"}
NULLABLE_NUM = {"type": ["number", "null"]}
NULLABLE_STR = {"type": ["string", "null"]}
FEATURE = {"$ref": "#/components/schemas/Feature"}
COLLECTION = {"$ref": "#/components/schemas/FeatureCollection"}
META = {"$ref": "#/components/schemas/Meta"}

def envelope(data, meta=False, success=True):
    props = {"data": data}
    if success:
        props["success"] = BOOL
    if meta:
        props["meta"] = META
    return obj(props, props.keys())

POINT_DATA = {"longitude": NUM, "latitude": NUM}
STATS = {"date": STR, "crs": STR, "resolution_m": NUM,
         "total_pixels": INT, "valid_pixels": INT, "nodata_pixels": INT, "valid_percentage": NUM,
         "minimum": NUM, "maximum": NUM, "mean": NUM, "standard_deviation": NUM}
RASTER_METADATA = obj({"filename": STR, "width": INT, "height": INT, "band_count": INT,
                       "crs": NULLABLE_STR, "bounds": obj({k: NUM for k in ("left","bottom","right","top")}),
                       "resolution": {"type":"array","items":NUM}, "dtype":{"type":"array","items":STR},
                       "nodata": NULLABLE_NUM})
RESULT = obj({"status": STR, "data": {"type": ["object", "null"]}, "message": STR}, ("status","data"))
UNTYPED = {
    "/ready": envelope(obj({"status": STR}, ("status",))),
    "/neighborhoods": envelope(COLLECTION, meta=True, success=False),
    "/neighborhoods/{neighborhood_id}": FEATURE,
    "/services": envelope(COLLECTION, meta=True, success=False),
    "/services/{service_id}": FEATURE,
    "/rasters/{filename}/metadata": envelope(RASTER_METADATA),
    "/ndvi/at-point": envelope(obj({**POINT_DATA,"ndvi":NULLABLE_NUM,"status":STR,"date":STR,"crs":STR})),
    "/lst/at-point": envelope(obj({**POINT_DATA,"lst":NULLABLE_NUM,"status":STR,"date":STR,"crs":STR,"unit":STR})),
    "/landcover/at-point": envelope(obj({**POINT_DATA,"class_code":{"type":["integer","null"]},"class_name":NULLABLE_STR,"is_nodata":BOOL})),
    "/ndvi/statistics": envelope(obj({**STATS,"negative_pixels":INT,"zero_pixels":INT,"positive_pixels":INT})),
    "/lst/statistics": envelope(obj({**STATS,"unit":STR})),
    "/landcover/statistics": envelope(obj({"filename":STR,"total_pixels":INT,"valid_pixels":INT,"nodata_pixels":INT,"total_area_km2":NUM,
               "classes":{"type":"array","items":obj({"class_code":INT,"class_name":STR,"pixel_count":INT,"percentage":NUM,"area_km2":NUM})}})),
    "/context": envelope(obj({"location":obj({"lon":NUM,"lat":NUM}),"neighborhood":{"type":["object","null"]},"landcover":RESULT,"ndvi":RESULT,"lst":RESULT,"nearby_services":COLLECTION})),
}

def install(app):
    base_openapi = app.openapi

    def custom_openapi():
        schema = base_openapi()
        schema["info"]["description"] = (
            "PostGIS vector operations and Tehran GeoTIFF raster analysis. WGS84 GeoJSON uses longitude, latitude; "
            "distance and radius are meters. Feature lists have bounded pagination. Raster statistics use a "
            "process-local TTL cache; vector reads are uncached. X-Request-ID is returned on responses. "
            "Real datasets and database setup are required. Prediction endpoints serve configured, precomputed results; synthetic examples require explicit opt-in."
        )
        components = schema.setdefault("components", {}).setdefault("schemas", {})
        err = ErrorResponse.model_json_schema(ref_template="#/components/schemas/{model}")
        components.update(err.pop("$defs", {}))
        components["ErrorResponse"] = err
        request_header = {"name":"X-Request-ID","in":"header","required":False,
                          "description":"Optional correlation ID (1–64 ASCII letters, digits, dot, underscore or hyphen). Invalid values are replaced.",
                          "schema":{"type":"string","maxLength":64}}
        header = {"description":"Request correlation identifier.", "schema":{"type":"string"}}
        for path, methods in schema.get("paths", {}).items():
            short = path.removeprefix(P)
            for verb, op in methods.items():
                if (verb, short) not in OPS:
                    continue
                op["summary"], op["description"] = OPS[(verb,short)]
                params = op.setdefault("parameters", [])
                if not any(p.get("name") == "X-Request-ID" for p in params):
                    params.append(request_header)
                for param in params:
                    param.setdefault("description", PARAMS.get(param["name"], param["name"].replace("_"," ") + "."))
                if short in REQUEST_EXAMPLES and verb in {"post","put"}:
                    for media in op.get("requestBody",{}).get("content",{}).values():
                        media["example"] = REQUEST_EXAMPLES[short]
                responses = op.setdefault("responses", {})
                if short in UNTYPED and "200" in responses:
                    responses["200"]["content"] = {"application/json":{"schema":UNTYPED[short]}}
                if short == "/rasters/{filename}/download":
                    responses["200"]["content"] = {"image/tiff":{"schema":{"type":"string","format":"binary"}}}
                if short != "/health" and (short.startswith(("/layers","/spatial","/neighborhoods","/services","/context")) or short == "/ready"):
                    responses.setdefault("503", {"description":"Database unavailable"})
                if short.startswith(("/neighborhoods","/services","/rasters","/ndvi","/lst","/landcover")):
                    responses.setdefault("404", {"description":"Data or file not found"})
                    responses.setdefault("400", {"description":"Invalid spatial input or file request"})
                if verb in {"post","put"}:
                    responses.setdefault("400", {"description":"Malformed JSON or invalid request"})
                responses.setdefault("500", {"description":"Unexpected server error"})
                for code, response in responses.items():
                    response.setdefault("headers", {})["X-Request-ID"] = header
                    if code.startswith(("4","5")):
                        response["content"] = {"application/json":{"schema":{"$ref":"#/components/schemas/ErrorResponse"}}}
                        if code == "422":
                            response["content"]["application/json"]["example"] = ERROR_EXAMPLE
        return schema
    app.openapi = custom_openapi
