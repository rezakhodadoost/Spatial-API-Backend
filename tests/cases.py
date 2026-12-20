"""Single source of truth for the input-validation test matrix.

Every row is used twice:
  * tests/test_cases.py   -> parametrized pytest tests
  * tests/tools/generate_reports.py -> markdown reports (valid/invalid inputs,
    coordinate/date bounds, filters/pagination)

`issue` links a case to a documented defect in docs/testing/Issues_Log.md.
A case with an issue is run as a *strict* xfail: the suite stays green while the
defect exists and turns red (XPASS) as soon as it is fixed, which reminds the
team to remove the marker.

Reference order when the two project documents disagree:
  1. docs/api/API_Contract_Revised.md  (the backend was built from it)
  2. docs/api/Validation_Specification_Revised.md (marked provisional)
"""
from dataclasses import dataclass
from typing import Any, Optional, Union

P = "/api/v1"
FEATURES = f"{P}/layers/l_01/features"
LAYERS = f"{P}/layers"
NEARBY = f"{P}/spatial/nearby"
NEAREST = f"{P}/spatial/nearest"
DISTANCE = f"{P}/spatial/distance"
WITHIN = f"{P}/spatial/within"
INTERSECTS = f"{P}/spatial/intersects"
BUFFER = f"{P}/spatial/buffer"

NOBODY = object()  # sentinel: request has no JSON body

POLY = {"type": "Polygon", "coordinates": [[[51.3, 35.6], [51.5, 35.6], [51.5, 35.8], [51.3, 35.8], [51.3, 35.6]]]}
OPEN_POLY = {"type": "Polygon", "coordinates": [[[51.3, 35.6], [51.5, 35.6], [51.5, 35.8], [51.3, 35.8]]]}
BAD_COORD_POLY = {"type": "Polygon", "coordinates": [[[500, 95], [51.5, 35.6], [51.5, 35.8], [500, 95]]]}
POINT = {"type": "Point", "coordinates": [51.389, 35.6892]}


@dataclass(frozen=True)
class Case:
    id: str
    group: str
    desc: str
    method: str
    path: str
    status: Union[int, tuple]
    code: Optional[str] = None
    query: str = ""
    body: Any = NOBODY
    raw: Optional[str] = None
    ctype: Optional[str] = None
    issue: Optional[str] = None

    @property
    def valid(self) -> bool:
        return self.status == 200 or self.status == 201

    @property
    def url(self) -> str:
        return self.path + (f"?{self.query}" if self.query else "")


def _g(cid, group, desc, path, query, status=200, code=None, issue=None):
    return Case(cid, group, desc, "GET", path, status, code, query=query, issue=issue)


def _p(cid, group, desc, path, body=NOBODY, status=200, code=None, raw=None, ctype=None,
       issue=None, method="POST"):
    return Case(cid, group, desc, method, path, status, code, body=body, raw=raw, ctype=ctype, issue=issue)


V = "VALIDATION_ERROR"

# ------------------------------------------------------------------ coordinates
COORDS = [
    _g("COORD-01", "coordinates", "valid point in Tehran", NEARBY, "lat=35.7&lng=51.4&radius=500"),
    _g("COORD-02", "coordinates", "lower global bound (-90,-180) is inclusive", NEARBY, "lat=-90&lng=-180&radius=1"),
    _g("COORD-03", "coordinates", "upper global bound (90,180) is inclusive", NEARBY, "lat=90&lng=180&radius=1"),
    _g("COORD-04", "coordinates", "Tehran study-area SW corner (35.5, 51.05)", NEARBY, "lat=35.5&lng=51.05&radius=500"),
    _g("COORD-05", "coordinates", "lat just above 90", NEARBY, "lat=90.0001&lng=51.4&radius=500", 422, V),
    _g("COORD-06", "coordinates", "lat just below -90", NEARBY, "lat=-90.0001&lng=51.4&radius=500", 422, V),
    _g("COORD-07", "coordinates", "lng just above 180", NEARBY, "lat=35.7&lng=180.0001&radius=500", 422, V),
    _g("COORD-08", "coordinates", "lng just below -180", NEARBY, "lat=35.7&lng=-180.0001&radius=500", 422, V),
    _g("COORD-09", "coordinates", "lat=95", NEARBY, "lat=95&lng=51.4&radius=500", 422, V),
    _g("COORD-10", "coordinates", "lat is not a number", NEARBY, "lat=abc&lng=51.4&radius=500", 422, V),
    _g("COORD-11", "coordinates", "lng is not a number", NEARBY, "lat=35.7&lng=abc&radius=500", 422, V),
    _g("COORD-12", "coordinates", "lat empty", NEARBY, "lat=&lng=51.4&radius=500", 422, V),
    _g("COORD-13", "coordinates", "comma as decimal separator (35,7)", NEARBY, "lat=35,7&lng=51.4&radius=500", 422, V),
    _g("COORD-14", "coordinates", "lat=NaN", NEARBY, "lat=NaN&lng=51.4&radius=500", 422, V),
    _g("COORD-15", "coordinates", "lat=Infinity", NEARBY, "lat=Infinity&lng=51.4&radius=500", 422, V),
    _g("COORD-16", "coordinates", "Persian digits in lat", NEARBY, "lat=%DB%B3%DB%B5.%DB%B7&lng=51.4&radius=500", 422, V),
    _g("COORD-17", "coordinates", "lat missing", NEARBY, "lng=51.4&radius=500", 422, V),
    _g("COORD-18", "coordinates", "lng missing", NEARBY, "lat=35.7&radius=500", 422, V),
    _g("COORD-19", "coordinates", "radius missing", NEARBY, "lat=35.7&lng=51.4", 422, V),
    _g("COORD-20", "coordinates", "radius = 0", NEARBY, "lat=35.7&lng=51.4&radius=0", 422, V),
    _g("COORD-21", "coordinates", "radius negative", NEARBY, "lat=35.7&lng=51.4&radius=-5", 422, V),
    _g("COORD-22", "coordinates", "radius above 50000 m", NEARBY, "lat=35.7&lng=51.4&radius=50001", 422, V),
    _g("COORD-23", "coordinates", "radius = 50000 m (inclusive max)", NEARBY, "lat=35.7&lng=51.4&radius=50000"),
    _g("COORD-24", "coordinates", "radius tiny but > 0", NEARBY, "lat=35.7&lng=51.4&radius=0.0001"),
    _g("COORD-25", "coordinates", "valid global point outside Tehran (Paris)", NEARBY,
       "lat=48.85&lng=2.35&radius=500", 422, "OUT_OF_STUDY_AREA", issue="ISS-13"),
    _g("COORD-26", "coordinates", "lat/lng swapped (lat=51.4, lng=35.7)", NEARBY,
       "lat=51.4&lng=35.7&radius=500", 422, "OUT_OF_STUDY_AREA", issue="ISS-13"),
    _g("COORD-27", "coordinates", "exponent notation lat=1e1 (spec: reject)", NEARBY,
       "lat=1e1&lng=51.4&radius=500", 422, V, issue="ISS-14"),
    _g("COORD-28", "coordinates", "lat=.5 without leading zero (spec: reject)", NEARBY,
       "lat=.5&lng=51.4&radius=500", 422, V, issue="ISS-14"),
    _g("NEAREST-01", "coordinates", "nearest: k=1 (default)", NEAREST, "lat=35.7&lng=51.4"),
    _g("NEAREST-02", "coordinates", "nearest: k=50 (max)", NEAREST, "lat=35.7&lng=51.4&k=50"),
    _g("NEAREST-03", "coordinates", "nearest: k=0", NEAREST, "lat=35.7&lng=51.4&k=0", 422, V),
    _g("NEAREST-04", "coordinates", "nearest: k=51", NEAREST, "lat=35.7&lng=51.4&k=51", 422, V),
    _g("NEAREST-05", "coordinates", "nearest: k=2.5", NEAREST, "lat=35.7&lng=51.4&k=2.5", 422, V),
    _g("NEAREST-06", "coordinates", "nearest: lng missing", NEAREST, "lat=35.7", 422, V),
    _g("NEAREST-07", "coordinates", "nearest: unknown layer_id", NEAREST, "lat=35.7&lng=51.4&layer_id=zz", 404, "NOT_FOUND"),
    _g("DIST-01", "coordinates", "distance: two valid points", DISTANCE, "from_lat=35.7&from_lng=51.4&to_lat=35.71&to_lng=51.41"),
    _g("DIST-02", "coordinates", "distance: to_lng missing", DISTANCE, "from_lat=35.7&from_lng=51.4&to_lat=35.71", 422, V),
    _g("DIST-03", "coordinates", "distance: from_lat=100", DISTANCE, "from_lat=100&from_lng=51.4&to_lat=35.71&to_lng=51.41", 422, V),
]

# ------------------------------------------------------------------ bbox
BBOX = [
    _g("BBOX-01", "bbox", "valid Tehran bbox", FEATURES, "bbox=51.3,35.6,51.5,35.8"),
    _g("BBOX-02", "bbox", "valid whole-world bbox", FEATURES, "bbox=-180,-90,180,90"),
    _g("BBOX-03", "bbox", "only 3 values", FEATURES, "bbox=51.3,35.6,51.4", 400, "INVALID_BBOX"),
    _g("BBOX-04", "bbox", "5 values", FEATURES, "bbox=51.3,35.6,51.5,35.8,1", 400, "INVALID_BBOX"),
    _g("BBOX-05", "bbox", "non-numeric values", FEATURES, "bbox=a,b,c,d", 400, "INVALID_BBOX"),
    _g("BBOX-06", "bbox", "minLng > maxLng", FEATURES, "bbox=51.5,35.6,51.3,35.8", 400, "INVALID_BBOX"),
    _g("BBOX-07", "bbox", "minLat > maxLat", FEATURES, "bbox=51.3,35.8,51.5,35.6", 400, "INVALID_BBOX"),
    _g("BBOX-08", "bbox", "empty bbox", FEATURES, "bbox=", 400, "INVALID_BBOX"),
    _g("BBOX-09", "bbox", "lng outside +-180", FEATURES, "bbox=200,35,201,36", 400, "INVALID_BBOX"),
    _g("BBOX-10", "bbox", "lat outside +-90", FEATURES, "bbox=51,95,52,96", 400, "INVALID_BBOX"),
    _g("BBOX-11", "bbox", "NaN value", FEATURES, "bbox=NaN,35.6,51.5,35.8", 400, "INVALID_BBOX"),
    _g("BBOX-12", "bbox", "Infinity value", FEATURES, "bbox=51.3,35.6,Infinity,35.8", 400, "INVALID_BBOX"),
    _g("BBOX-13", "bbox", "only commas", FEATURES, "bbox=,,,", 400, "INVALID_BBOX"),
]

# ------------------------------------------------------------------ limit / offset
PAGING = [
    _g("PAGE-01", "pagination", "defaults (no limit/offset)", FEATURES, ""),
    _g("PAGE-02", "pagination", "limit=1", FEATURES, "limit=1"),
    _g("PAGE-03", "pagination", "limit=1000 (max)", FEATURES, "limit=1000"),
    _g("PAGE-04", "pagination", "limit=1&offset=0", FEATURES, "limit=1&offset=0"),
    _g("PAGE-05", "pagination", "offset beyond total -> empty page, not error", FEATURES, "offset=100000"),
    _g("PAGE-06", "pagination", "offset only (limit takes default)", FEATURES, "offset=1"),
    _g("PAGE-07", "pagination", "limit=0", FEATURES, "limit=0", 422, V),
    _g("PAGE-08", "pagination", "limit=1001", FEATURES, "limit=1001", 422, V),
    _g("PAGE-09", "pagination", "limit negative", FEATURES, "limit=-1", 422, V),
    _g("PAGE-10", "pagination", "limit not a number", FEATURES, "limit=abc", 422, V),
    _g("PAGE-11", "pagination", "limit decimal 10.5", FEATURES, "limit=10.5", 422, V),
    _g("PAGE-12", "pagination", "limit empty", FEATURES, "limit=", 422, V),
    _g("PAGE-13", "pagination", "limit=1e2", FEATURES, "limit=1e2", 422, V),
    _g("PAGE-14", "pagination", "limit in Persian digits", FEATURES, "limit=%DB%B2%DB%B0", 422, V),
    _g("PAGE-15", "pagination", "limit above int32", FEATURES, "limit=2147483648", 422, V),
    _g("PAGE-16", "pagination", "offset negative", FEATURES, "offset=-1", 422, V),
    _g("PAGE-17", "pagination", "offset not a number", FEATURES, "offset=abc", 422, V),
    _g("PAGE-18", "pagination", "offset decimal", FEATURES, "offset=10.5", 422, V),
    _g("PAGE-19", "pagination", "offset empty", FEATURES, "offset=", 422, V),
    _g("PAGE-20", "pagination", "limit=10.0 (spec: integers only)", FEATURES, "limit=10.0", 422, V, issue="ISS-14"),
    _g("PAGE-21", "pagination", "duplicated limit (limit=5&limit=10)", FEATURES, "limit=5&limit=10",
       400, "DUPLICATE_PARAMETER", issue="ISS-08"),
    _g("PAGE-22", "pagination", "misspelled parameter (limt=5)", FEATURES, "limt=5",
       400, "UNKNOWN_PARAMETER", issue="ISS-08"),
    _g("PAGE-23", "pagination", "nearby: limit=500 (max)", NEARBY, "lat=35.7&lng=51.4&radius=500&limit=500"),
    _g("PAGE-24", "pagination", "nearby: limit=501", NEARBY, "lat=35.7&lng=51.4&radius=500&limit=501", 422, V),
    _g("PAGE-25", "pagination", "layers: limit=100 (max)", LAYERS, "limit=100"),
    _g("PAGE-26", "pagination", "layers: limit=101", LAYERS, "limit=101", 422, V),
    _g("PAGE-27", "pagination", "layers: offset=-1", LAYERS, "offset=-1", 422, V),
    _g("PAGE-28", "pagination", "layers: invalid geometry_type", LAYERS, "geometry_type=Foo", 422, V),
    _g("PAGE-29", "pagination", "layers: valid geometry_type", LAYERS, "geometry_type=Point"),
]

# ------------------------------------------------------------------ date filter
# The date / class filters are required by the task but are not implemented yet
# (parameters are silently ignored). The host endpoint is /layers/{id}/features
# for now; the Validation spec places them on /landcover.
DATE = [
    _g("DATE-01", "date", "valid date", FEATURES, "date=2025-03-21"),
    _g("DATE-02", "date", "valid leap day 2024-02-29", FEATURES, "date=2024-02-29"),
    _g("DATE-03", "date", "earliest allowed date 2015-06-23", FEATURES, "date=2015-06-23"),
    _g("DATE-04", "date", "valid range start_date/end_date", FEATURES, "start_date=2025-01-01&end_date=2025-06-01"),
    _g("DATE-05", "date", "slash separator 2025/03/21", FEATURES, "date=2025/03/21", 422, V, issue="ISS-10"),
    _g("DATE-06", "date", "day-month-year 21-03-2025", FEATURES, "date=21-03-2025", 422, V, issue="ISS-10"),
    _g("DATE-07", "date", "no zero padding 2025-3-21", FEATURES, "date=2025-3-21", 422, V, issue="ISS-10"),
    _g("DATE-08", "date", "compact 20250321", FEATURES, "date=20250321", 422, V, issue="ISS-10"),
    _g("DATE-09", "date", "datetime instead of date", FEATURES, "date=2025-03-21T10:00:00Z", 422, V, issue="ISS-10"),
    _g("DATE-10", "date", "non-existent day 2025-02-30", FEATURES, "date=2025-02-30", 422, V, issue="ISS-10"),
    _g("DATE-11", "date", "2023-02-29 (not a leap year)", FEATURES, "date=2023-02-29", 422, V, issue="ISS-10"),
    _g("DATE-12", "date", "month 13", FEATURES, "date=2025-13-01", 422, V, issue="ISS-10"),
    _g("DATE-13", "date", "before 2015-06-23", FEATURES, "date=2010-01-01", 422, V, issue="ISS-10"),
    _g("DATE-14", "date", "future date", FEATURES, "date=2030-01-01", 422, V, issue="ISS-10"),
    _g("DATE-15", "date", "Persian (Jalali) date 1405-08-20", FEATURES, "date=1405-08-20", 422, V, issue="ISS-10"),
    _g("DATE-16", "date", "empty date", FEATURES, "date=", 422, V, issue="ISS-10"),
    _g("DATE-17", "date", "garbage date", FEATURES, "date=abc", 422, V, issue="ISS-10"),
    _g("DATE-18", "date", "date together with start_date", FEATURES, "date=2025-03-21&start_date=2025-01-01",
       400, "INVALID_PARAMETER_COMBINATION", issue="ISS-10"),
    _g("DATE-19", "date", "start_date after end_date", FEATURES, "start_date=2025-06-01&end_date=2025-01-01",
       400, "INVALID_PARAMETER_COMBINATION", issue="ISS-10"),
    _g("DATE-20", "date", "range longer than 366 days", FEATURES, "start_date=2023-01-01&end_date=2025-01-01",
       400, "INVALID_PARAMETER_COMBINATION", issue="ISS-10"),
]

# ------------------------------------------------------------------ class filter
CLASS = [
    _g("CLASS-01", "class", "unknown enum value class=xyz", FEATURES, "class=xyz", 422, V, issue="ISS-10"),
    _g("CLASS-02", "class", "upper-case enum value class=Water", FEATURES, "class=Water", 422, V, issue="ISS-10"),
    _g("CLASS-03", "class", "empty class", FEATURES, "class=", 422, V, issue="ISS-10"),
]

# ------------------------------------------------------------------ request bodies
BODY = [
    _p("BODY-01", "body", "within: valid polygon", WITHIN, {"geometry": POLY}),
    _p("BODY-02", "body", "within: limit=0", WITHIN, {"geometry": POLY, "limit": 0}, 422, V),
    _p("BODY-03", "body", "within: limit=1001", WITHIN, {"geometry": POLY, "limit": 1001}, 422, V),
    _p("BODY-04", "body", "within: offset=-1", WITHIN, {"geometry": POLY, "offset": -1}, 422, V),
    _p("BODY-05", "body", "within: geometry missing", WITHIN, {"layer_id": "l_01"}, 422, V),
    _p("BODY-06", "body", "within: geometry is a Point (Polygon/MultiPolygon required)", WITHIN,
       {"geometry": POINT}, 422, V, issue="ISS-06"),
    _p("BODY-07", "body", "within: open (unclosed) polygon", WITHIN,
       {"geometry": OPEN_POLY}, 400, "INVALID_GEOMETRY", issue="ISS-07"),
    _p("BODY-08", "body", "within: coordinates out of range (500, 95)", WITHIN,
       {"geometry": BAD_COORD_POLY}, (400, 422), None, issue="ISS-05"),
    _p("BODY-09", "body", "within: unknown layer_id", WITHIN, {"geometry": POLY, "layer_id": "zz"}, 404, "NOT_FOUND"),
    _p("BODY-10", "body", "within: malformed JSON", WITHIN, raw="{bad", ctype="application/json",
       status=400, code="BAD_REQUEST", issue="ISS-02"),
    _p("BODY-11", "body", "within: Content-Type text/plain", WITHIN, raw="x", ctype="text/plain",
       status=415, code="UNSUPPORTED_MEDIA_TYPE", issue="ISS-04"),
    _p("BODY-12", "body", "intersects: valid polygon", INTERSECTS, {"geometry": POLY}),
    _p("BODY-13", "body", "intersects: unknown layer_id", INTERSECTS, {"geometry": POLY, "layer_id": "zz"}, 404, "NOT_FOUND"),
    _p("BODY-14", "body", "intersects: coordinates out of range", INTERSECTS,
       {"geometry": BAD_COORD_POLY}, (400, 422), None, issue="ISS-05"),
    _p("BODY-15", "body", "buffer: valid", BUFFER, {"geometry": POINT, "distance": 500}),
    _p("BODY-16", "body", "buffer: distance=0", BUFFER, {"geometry": POINT, "distance": 0}, 422, V),
    _p("BODY-17", "body", "buffer: distance above 100000", BUFFER, {"geometry": POINT, "distance": 100001}, 422, V),
    _p("BODY-18", "body", "buffer: segments=3", BUFFER, {"geometry": POINT, "distance": 500, "segments": 3}, 422, V),
    _p("BODY-19", "body", "buffer: segments=65", BUFFER, {"geometry": POINT, "distance": 500, "segments": 65}, 422, V),
    _p("BODY-20", "body", "buffer: distance missing", BUFFER, {"geometry": POINT}, 422, V),
    _p("BODY-21", "body", "create layer: valid", LAYERS, {"name": "Parks", "geometry_type": "Point"}, 201),
    _p("BODY-22", "body", "create layer: empty name", LAYERS, {"name": "", "geometry_type": "Point"}, 422, V),
    _p("BODY-23", "body", "create layer: name of 101 characters", LAYERS, {"name": "a" * 101, "geometry_type": "Point"}, 422, V),
    _p("BODY-24", "body", "create layer: srid=3857", LAYERS, {"name": "a", "geometry_type": "Point", "srid": 3857}, 422, V),
    _p("BODY-25", "body", "create layer: geometry_type missing", LAYERS, {"name": "a"}, 422, V),
    _p("BODY-26", "body", "create layer: invalid geometry_type", LAYERS, {"name": "a", "geometry_type": "Circle"}, 422, V),
    _p("BODY-27", "body", "create layer: malformed JSON", LAYERS, raw="{bad", ctype="application/json",
       status=400, code="BAD_REQUEST", issue="ISS-02"),
    _p("BODY-28", "body", "create feature: valid point", FEATURES,
       {"type": "Feature", "geometry": POINT, "properties": {"name": "x", "category": "park"}}, 201),
    _p("BODY-29", "body", "create feature: lng=500, lat=95", FEATURES,
       {"type": "Feature", "geometry": {"type": "Point", "coordinates": [500, 95]}}, 422, V, issue="ISS-05"),
    _p("BODY-30", "body", "create feature: unknown geometry type", FEATURES,
       {"type": "Feature", "geometry": {"type": "Circle", "coordinates": [51, 35]}}, 422, V),
    _p("BODY-31", "body", "create feature: wrong 'type' member", FEATURES,
       {"type": "Feat", "geometry": POINT}, 422, V),
    _p("BODY-32", "body", "create feature: properties larger than 10 KB", FEATURES,
       {"type": "Feature", "geometry": POINT, "properties": {"x": "a" * 20000}}, 413, "PAYLOAD_TOO_LARGE", issue="ISS-19"),
    _p("BODY-33", "body", "create feature: unknown layer", f"{P}/layers/zz/features",
       {"type": "Feature", "geometry": POINT}, 404, "NOT_FOUND"),
    _p("BODY-34", "body", "create feature: Polygon in a Point layer", FEATURES,
       {"type": "Feature", "geometry": POLY}, 422, V, issue="ISS-05"),
    _p("BODY-35", "body", "update feature: empty body {}", f"{FEATURES}/f_1001", {}, 422, V, method="PUT"),
    _p("BODY-36", "body", "update feature: unknown feature", f"{FEATURES}/nope", {"properties": {"a": 1}},
       404, "NOT_FOUND", method="PUT"),
    _p("BODY-37", "body", "update feature: valid properties", f"{FEATURES}/f_1001", {"properties": {"a": 1}}, method="PUT"),
]

# ------------------------------------------------------------------ resources / routing
ROUTING = [
    _g("RES-01", "routing", "unknown route", f"{P}/nope", "", 404, "NOT_FOUND"),
    _g("RES-02", "routing", "unknown layer", f"{LAYERS}/zz", "", 404, "NOT_FOUND"),
    _g("RES-03", "routing", "unknown feature", f"{FEATURES}/zz", "", 404, "NOT_FOUND"),
    _g("RES-04", "routing", "features of unknown layer", f"{LAYERS}/zz/features", "", 404, "NOT_FOUND"),
    Case("RES-05", "routing", "DELETE on /health (method not allowed)", "DELETE", f"{P}/health", 405,
         "METHOD_NOT_ALLOWED", issue="ISS-03"),
    _g("RES-06", "routing", "health", f"{P}/health", ""),
]

ALL_CASES = COORDS + BBOX + PAGING + DATE + CLASS + BODY + ROUTING
