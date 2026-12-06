"""Tests for /landcover, /ndvi, /lst (Task 4).

Unit tests need no database. Integration tests need TEST_DATABASE_URL (a
THROWAWAY PostGIS database with the postgis_raster extension). Fixtures are the
SYNTHETIC rasters in sql/sample_raster_TEST_ONLY.sql (see its header for the
exact pixel layout used by the expected values below).
"""

from __future__ import annotations

import importlib
import os
import uuid
from pathlib import Path

import psycopg
import pytest
from fastapi.testclient import TestClient

from backend import geojson
from backend.api_errors import ApiError
from backend.services.filters import build_date_filter, parse_bbox, resolve_mode

SQL_DIR = Path(__file__).resolve().parent.parent / "sql"
TEST_URL = os.getenv("TEST_DATABASE_URL")
requires_db = pytest.mark.skipif(not TEST_URL, reason="TEST_DATABASE_URL is not set")

# bbox order required by Task 4: maxLat,maxLon,minLat,minLon
FULL = "35.70,51.40,35.60,51.30"


def _reload_all():
    from backend.db import connection
    from backend.repositories import _common
    from config import settings

    connection.close_pool()
    settings.reset_settings_cache()
    _common.clear_srid_cache()


# ------------------------------------------------------------------ unit tests

def test_parse_bbox_uses_task4_order():
    box = parse_bbox("35.70,51.40,35.60,51.30")
    assert (box.max_lat, box.max_lon, box.min_lat, box.min_lon) == (35.70, 51.40, 35.60, 51.30)


@pytest.mark.parametrize(
    "value",
    ["", "1,2,3", "a,b,c,d", "35.6,51.3,35.7,51.4", "91,51.4,35.6,51.3", "35.7,181,35.6,51.3", "35.7,51.3,35.7,51.3", "nan,1,0,0"],
)
def test_parse_bbox_rejects_invalid(value):
    with pytest.raises(ApiError) as info:
        parse_bbox(value)
    assert info.value.code == "INVALID_BBOX"


def test_parse_bbox_too_large():
    with pytest.raises(ApiError) as info:
        parse_bbox("37,52,35,50", max_area_deg2=0.25)
    assert info.value.code == "BBOX_TOO_LARGE"


def test_date_filter_variants():
    assert build_date_filter("2025-06-01").start == build_date_filter("2025-06-01").end
    w = build_date_filter(None, "2025-01-01", "2025-02-01")
    assert w.start.isoformat() == "2025-01-01" and w.end.isoformat() == "2025-02-01"
    assert not build_date_filter().active
    for bad in (("2025-13-01", None, None), ("20250601", None, None), ("2025-06-01", "2025-01-01", None), (None, "2025-03-01", "2025-01-01")):
        with pytest.raises(ApiError) as info:
            build_date_filter(*bad)
        assert info.value.status_code == 422


def test_resolve_mode():
    assert resolve_mode(1.0, 2.0, None) == "point"
    assert resolve_mode(None, None, FULL) == "area"
    for args in ((1.0, None, None), (None, 2.0, None), (1.0, 2.0, FULL), (None, None, None)):
        with pytest.raises(ApiError):
            resolve_mode(*args)


def test_geojson_validator_catches_problems():
    good = geojson.make_feature_collection(
        [geojson.make_feature("a", {"type": "Polygon", "coordinates": [[[51, 35], [52, 35], [52, 36], [51, 35]]]}, {})]
    )
    assert geojson.validate_feature_collection(good) == []
    swapped = geojson.make_feature_collection(
        [geojson.make_feature("a", {"type": "Point", "coordinates": [35.7, 151.0]}, {})]
    )
    assert any("latitude" in p for p in geojson.validate_feature_collection(swapped))
    assert geojson.validate_feature_collection({"type": "Feature"})
    assert geojson.validate_feature_collection({"type": "FeatureCollection", "features": "x"})
    empty = geojson.make_feature_collection([geojson.make_feature("a", {"type": "Polygon", "coordinates": []}, {})])
    assert any("empty" in p for p in geojson.validate_feature_collection(empty))
    dup = geojson.make_feature_collection([geojson.make_feature("a", {"type": "Point", "coordinates": [1, 2]}, {})] * 2)
    assert any("duplicate" in p for p in geojson.validate_feature_collection(dup))


# ---------------------------------------------------------- integration tests

@pytest.fixture(scope="module")
def db_schema():
    if not TEST_URL:
        pytest.skip("TEST_DATABASE_URL is not set")
    name = f"t4_{uuid.uuid4().hex[:10]}"
    with psycopg.connect(TEST_URL, autocommit=True) as admin:
        admin.execute("CREATE EXTENSION IF NOT EXISTS postgis")
        admin.execute("CREATE EXTENSION IF NOT EXISTS postgis_raster")
        admin.execute(f'CREATE SCHEMA "{name}"')
        admin.execute(f'SET search_path TO "{name}", public')
        admin.execute((SQL_DIR / "schema_raster.sql").read_text(encoding="utf-8"))
        admin.execute((SQL_DIR / "sample_raster_TEST_ONLY.sql").read_text(encoding="utf-8"))
    yield name
    with psycopg.connect(TEST_URL, autocommit=True) as admin:
        admin.execute(f'DROP SCHEMA "{name}" CASCADE')


@pytest.fixture()
def client(db_schema, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", TEST_URL)
    monkeypatch.setenv("DB_SCHEMA", db_schema)
    for var in ("DB_LANDCOVER_RASTER_TABLE", "DB_NDVI_RASTER_TABLE", "DB_LST_RASTER_TABLE", "DB_LANDCOVER_CLASSES_TABLE"):
        monkeypatch.delenv(var, raising=False)
    _reload_all()
    from backend.main import app

    yield TestClient(app)
    from backend.db import connection

    connection.close_pool()


def _get(client, path, **params):
    return client.get(path, params=params)


# ---- landcover: point

@requires_db
@pytest.mark.parametrize(
    "lat, lon, code, name",
    [(35.65, 51.32, 50, "Built-up"), (35.65, 51.38, 10, "Tree cover"), (35.695, 51.305, 50, "Built-up")],
)
def test_landcover_point(client, lat, lon, code, name):
    r = _get(client, "/api/v1/landcover", lat=lat, lon=lon)
    assert r.status_code == 200
    d = r.json()["data"]
    assert d["status"] == "ok" and d["mode"] == "point"
    assert d["landcover"]["class_code"] == code and d["landcover"]["class_name"] == name
    assert d["landcover"]["pixel_value"] == code
    assert d["source_name"] == "TEST_FIXTURE" and d["source_date"] == "2021-01-01"
    assert d["resolution"]["crs"] == "EPSG:4326"
    assert d["resolution"]["pixel_size_x"] == pytest.approx(0.01)


@requires_db
def test_landcover_point_nodata_pixel(client):
    d = _get(client, "/api/v1/landcover", lat=35.605, lon=51.395).json()["data"]
    assert d["status"] == "nodata" and d["landcover"] is None and d["message"]


@requires_db
def test_landcover_point_outside_raster(client):
    r = _get(client, "/api/v1/landcover", lat=40.0, lon=60.0)
    assert r.status_code == 200
    d = r.json()["data"]
    assert d["status"] == "out_of_coverage" and d["landcover"] is None


@requires_db
def test_landcover_point_date_filter(client):
    ok = _get(client, "/api/v1/landcover", lat=35.65, lon=51.32, date="2021-01-01").json()["data"]
    assert ok["status"] == "ok"
    win = _get(client, "/api/v1/landcover", lat=35.65, lon=51.32, date_from="2020-01-01", date_to="2021-12-31").json()["data"]
    assert win["status"] == "ok"
    none = _get(client, "/api/v1/landcover", lat=35.65, lon=51.32, date="2022-01-01").json()["data"]
    assert none["status"] == "no_data_for_date"


@requires_db
def test_landcover_unknown_class_is_reported_not_hidden(client, db_schema):
    with psycopg.connect(TEST_URL, autocommit=True) as admin:
        admin.execute(f'SET search_path TO "{db_schema}", public')
        admin.execute("DELETE FROM landcover_classes WHERE class_code = 50")
    try:
        d = _get(client, "/api/v1/landcover", lat=35.65, lon=51.32).json()["data"]
        assert d["status"] == "unknown_class"
        assert d["landcover"]["pixel_value"] == 50 and d["landcover"]["class_name"] is None
    finally:
        with psycopg.connect(TEST_URL, autocommit=True) as admin:
            admin.execute(f'SET search_path TO "{db_schema}", public')
            admin.execute(
                "INSERT INTO landcover_classes VALUES (50, 50, 'Built-up', 'Test legend entry', '#FA0000', 'TEST_FIXTURE', NULL)"
            )


@requires_db
def test_landcover_classes_endpoint(client):
    r = _get(client, "/api/v1/landcover/classes")
    assert r.status_code == 200
    codes = [c["class_code"] for c in r.json()["data"]]
    assert codes == [10, 50]
    assert r.json()["data"][0]["color_hex"] == "#006400"


# ---- landcover: area (GeoJSON, filters, pagination)

@requires_db
def test_landcover_area_is_valid_geojson(client):
    r = _get(client, "/api/v1/landcover", bbox=FULL)
    assert r.status_code == 200
    body = r.json()
    fc = body["data"]
    assert geojson.validate_feature_collection(fc) == []
    assert body["meta"]["total"] == 2 and body["meta"]["count"] == 2 and body["meta"]["status"] == "ok"
    assert [f["properties"]["class_code"] for f in fc["features"]] == [10, 50]
    for f in fc["features"]:
        assert f["geometry"]["type"] == "Polygon"
        lon, lat = f["geometry"]["coordinates"][0][0]
        assert 51.3 <= lon <= 51.4 and 35.6 <= lat <= 35.7  # [lon, lat] order
        assert f["properties"]["source_name"] == "TEST_FIXTURE"
        assert f["properties"]["class_name"]

@requires_db
def test_landcover_area_nodata_not_polygonized(client):
    fc = _get(client, "/api/v1/landcover", bbox=FULL).json()["data"]
    tree = next(f for f in fc["features"] if f["properties"]["class_code"] == 10)
    ring = tree["geometry"]["coordinates"][0]
    xs = [p[0] for p in ring]
    ys = [p[1] for p in ring]
    # Tree cover spans lon 51.35..51.40, lat 35.60..35.70, with the SE pixel cut out:
    assert min(xs) == pytest.approx(51.35) and max(xs) == pytest.approx(51.40)
    assert (51.40, 35.60) not in [tuple(round(c, 4) for c in p) for p in ring]  # SE corner missing
    assert any(abs(p[0] - 51.39) < 1e-6 and abs(p[1] - 35.61) < 1e-6 for p in ring)  # notch corner


@requires_db
def test_landcover_class_filter(client):
    r = _get(client, "/api/v1/landcover", bbox=FULL, **{"class": 50}).json()
    assert r["meta"]["total"] == 1 and r["data"]["features"][0]["properties"]["class_code"] == 50
    assert r["meta"]["class_code"] == 50


@requires_db
def test_landcover_bbox_actually_restricts(client):
    # Eastern half only (lon 51.35..51.40) -> only tree cover
    r = _get(client, "/api/v1/landcover", bbox="35.70,51.40,35.60,51.36").json()
    assert [f["properties"]["class_code"] for f in r["data"]["features"]] == [10]
    # bbox that only touches the built-up part
    r = _get(client, "/api/v1/landcover", bbox="35.70,51.34,35.60,51.30").json()
    assert [f["properties"]["class_code"] for f in r["data"]["features"]] == [50]
    # clipped geometry stays inside the bbox
    for f in r["data"]["features"]:
        assert max(p[0] for p in f["geometry"]["coordinates"][0]) <= 51.34 + 1e-9


@requires_db
def test_landcover_bbox_with_class_that_is_absent_there(client):
    r = _get(client, "/api/v1/landcover", bbox="35.70,51.34,35.60,51.30", **{"class": 10})
    assert r.status_code == 200
    body = r.json()
    assert body["data"]["features"] == [] and body["meta"]["total"] == 0 and body["meta"]["status"] == "no_features"


@requires_db
def test_landcover_bbox_outside_raster(client):
    body = _get(client, "/api/v1/landcover", bbox="40.1,60.1,40.0,60.0").json()
    assert body["data"] == {"type": "FeatureCollection", "features": []}
    assert body["meta"]["status"] == "out_of_coverage" and body["meta"]["message"]


@requires_db
def test_landcover_combined_filters_and_date(client):
    ok = _get(client, "/api/v1/landcover", bbox=FULL, date="2021-01-01", limit=5, offset=0, **{"class": 10}).json()
    assert ok["meta"]["total"] == 1
    wrong = _get(client, "/api/v1/landcover", bbox=FULL, date="1999-01-01", **{"class": 10}).json()
    assert wrong["meta"]["status"] == "no_data_for_date" and wrong["data"]["features"] == []


@requires_db
def test_landcover_pagination_no_duplicates_and_stable(client):
    full = _get(client, "/api/v1/landcover", bbox=FULL).json()
    ids = [f["id"] for f in full["data"]["features"]]
    assert len(ids) == len(set(ids)) == 2
    p1 = _get(client, "/api/v1/landcover", bbox=FULL, limit=1, offset=0).json()
    p2 = _get(client, "/api/v1/landcover", bbox=FULL, limit=1, offset=1).json()
    p3 = _get(client, "/api/v1/landcover", bbox=FULL, limit=1, offset=2).json()
    assert [p["data"]["features"][0]["id"] for p in (p1, p2)] == ids
    assert p1["meta"]["total"] == p2["meta"]["total"] == p3["meta"]["total"] == 2  # total kept past the end
    assert p3["data"]["features"] == [] and p3["meta"]["count"] == 0
    again = _get(client, "/api/v1/landcover", bbox=FULL).json()
    assert [f["id"] for f in again["data"]["features"]] == ids  # ids are stable


@requires_db
@pytest.mark.parametrize(
    "params, status, code",
    [
        ({}, 422, "VALIDATION_ERROR"),
        ({"lat": 35.6}, 422, "VALIDATION_ERROR"),
        ({"lon": 51.3}, 422, "VALIDATION_ERROR"),
        ({"lat": 35.6, "lon": 51.3, "bbox": FULL}, 422, "VALIDATION_ERROR"),
        ({"lat": 91, "lon": 51.3}, 422, "VALIDATION_ERROR"),
        ({"lat": 35.6, "lon": 181}, 422, "VALIDATION_ERROR"),
        ({"lat": "abc", "lon": 51.3}, 422, "VALIDATION_ERROR"),
        ({"lat": 35.6, "lon": 51.3, "date": "2021-02-30"}, 422, "VALIDATION_ERROR"),
        ({"lat": 35.6, "lon": 51.3, "date": "2021-01-01", "date_from": "2020-01-01"}, 422, "VALIDATION_ERROR"),
        ({"lat": 35.6, "lon": 51.3, "class": 10}, 422, "VALIDATION_ERROR"),
        ({"bbox": "bad"}, 400, "INVALID_BBOX"),
        ({"bbox": "35.60,51.30,35.70,51.40"}, 400, "INVALID_BBOX"),  # min/max swapped
        ({"bbox": "37,52,35,50"}, 400, "BBOX_TOO_LARGE"),
        ({"bbox": FULL, "class": "abc"}, 422, "VALIDATION_ERROR"),
        ({"bbox": FULL, "class": 999}, 422, "VALIDATION_ERROR"),
        ({"bbox": FULL, "class": -1}, 422, "VALIDATION_ERROR"),
        ({"bbox": FULL, "limit": 0}, 422, "VALIDATION_ERROR"),
        ({"bbox": FULL, "limit": -5}, 422, "VALIDATION_ERROR"),
        ({"bbox": FULL, "limit": 1001}, 422, "VALIDATION_ERROR"),
        ({"bbox": FULL, "limit": "x"}, 422, "VALIDATION_ERROR"),
        ({"bbox": FULL, "offset": -1}, 422, "VALIDATION_ERROR"),
    ],
)
def test_landcover_invalid_requests(client, params, status, code):
    r = _get(client, "/api/v1/landcover", **params)
    assert r.status_code == status, r.text
    body = r.json()
    assert body["success"] is False and body["error"]["code"] == code
    assert body["error"]["details"]


@requires_db
def test_landcover_limit_at_maximum_is_accepted(client):
    assert _get(client, "/api/v1/landcover", bbox=FULL, limit=1000).status_code == 200


@requires_db
def test_landcover_no_raster_loaded(client, monkeypatch):
    monkeypatch.setenv("DB_LANDCOVER_RASTER_TABLE", "does_not_exist")
    _reload_all()
    d = _get(client, "/api/v1/landcover", lat=35.65, lon=51.32).json()["data"]
    assert d["status"] == "no_data_source"
    m = _get(client, "/api/v1/landcover", bbox=FULL).json()
    assert m["meta"]["status"] == "no_data_source" and m["data"]["features"] == []


@requires_db
def test_landcover_projected_raster_is_reprojected(client, db_schema, monkeypatch):
    """A raster stored in UTM 39N must still answer WGS84 requests and return WGS84 polygons."""
    with psycopg.connect(TEST_URL, autocommit=True) as admin:
        admin.execute(f'SET search_path TO "{db_schema}", public')
        admin.execute(
            "CREATE TABLE landcover_raster_utm AS SELECT rid, ST_Transform(rast, 32639, 'NearestNeighbour') AS rast, "
            "source_name, source_date, product_version FROM landcover_raster"
        )
        admin.execute("CREATE INDEX ON landcover_raster_utm USING GIST (ST_ConvexHull(rast))")
    monkeypatch.setenv("DB_LANDCOVER_RASTER_TABLE", "landcover_raster_utm")
    _reload_all()
    d = _get(client, "/api/v1/landcover", lat=35.65, lon=51.32).json()["data"]
    assert d["status"] == "ok" and d["landcover"]["class_code"] == 50
    assert d["resolution"]["crs"] == "EPSG:32639"
    d2 = _get(client, "/api/v1/landcover", lat=35.65, lon=51.38).json()["data"]
    assert d2["landcover"]["class_code"] == 10
    body = _get(client, "/api/v1/landcover", bbox="35.69,51.39,35.61,51.31").json()
    assert body["meta"]["total"] >= 2
    assert geojson.validate_feature_collection(body["data"]) == []
    lon, lat = body["data"]["features"][0]["geometry"]["coordinates"][0][0]
    assert 51 < lon < 52 and 35 < lat < 36  # WGS84, not UTM metres


# ---- NDVI / LST

@requires_db
def test_ndvi_point_latest_observation_by_default(client):
    d = _get(client, "/api/v1/ndvi", lat=35.655, lon=51.355).json()["data"]  # pixel x=6
    assert d["status"] == "ok" and d["mode"] == "point" and d["index"] == "ndvi"
    assert d["observation_date"] == "2025-07-01" and d["value"] == pytest.approx(0.30, abs=1e-4)
    assert d["unit"] == "dimensionless" and d["valid_range"] == [-1.0, 1.0]
    assert d["sources"] == ["TEST_FIXTURE"] and d["statistics"] is None


@requires_db
def test_ndvi_point_exact_date(client):
    d = _get(client, "/api/v1/ndvi", lat=35.655, lon=51.355, date="2025-06-01").json()["data"]
    assert d["observation_date"] == "2025-06-01" and d["value"] == pytest.approx(0.48, abs=1e-4)


@requires_db
def test_ndvi_invalid_and_nodata_pixels(client):
    inv = _get(client, "/api/v1/ndvi", lat=35.695, lon=51.305, date="2025-06-01").json()["data"]  # pixel (1,1) = 1.5
    assert inv["status"] == "invalid_value" and inv["value"] is None
    nod = _get(client, "/api/v1/ndvi", lat=35.695, lon=51.315, date="2025-06-01").json()["data"]  # pixel (2,1) NoData
    assert nod["status"] == "nodata" and nod["value"] is None and nod["message"]


@requires_db
def test_ndvi_area_statistics_ignore_invalid_and_nodata(client):
    d = _get(client, "/api/v1/ndvi", bbox=FULL, date="2025-06-01").json()["data"]
    assert d["mode"] == "area" and d["status"] == "ok"
    assert d["value"] is None  # a point value and an area summary are never mixed
    s = d["statistics"]
    assert s["valid_pixel_count"] == 98  # 100 - 1 invalid - 1 NoData
    assert s["mean"] == pytest.approx(43.76 / 98, abs=1e-3)
    assert s["min"] == pytest.approx(0.08, abs=1e-4) and s["max"] == pytest.approx(0.80, abs=1e-4)
    assert d["bbox"]["max_lat"] == 35.70 and d["bbox"]["min_lon"] == 51.30


@requires_db
def test_ndvi_area_default_is_latest_date_and_window_filter(client):
    latest = _get(client, "/api/v1/ndvi", bbox=FULL).json()["data"]
    assert latest["observation_date"] == "2025-07-01"
    assert latest["statistics"]["valid_pixel_count"] == 100
    assert latest["statistics"]["mean"] == pytest.approx(0.275, abs=1e-3)
    june = _get(client, "/api/v1/ndvi", bbox=FULL, date_from="2025-06-01", date_to="2025-06-30").json()["data"]
    assert june["observation_date"] == "2025-06-01" and june["statistics"]["valid_pixel_count"] == 98


@requires_db
def test_ndvi_sub_bbox_changes_statistics(client):
    east = _get(client, "/api/v1/ndvi", bbox="35.70,51.40,35.60,51.36", date="2025-07-01").json()["data"]["statistics"]
    west = _get(client, "/api/v1/ndvi", bbox="35.70,51.34,35.60,51.30", date="2025-07-01").json()["data"]["statistics"]
    assert east["mean"] > west["mean"]
    assert west["max"] == pytest.approx(0.20, abs=1e-3)  # x=4: the pixel that starts at the bbox edge is excluded


@requires_db
def test_ndvi_no_data_cases(client):
    assert _get(client, "/api/v1/ndvi", lat=35.655, lon=51.355, date="2020-01-01").json()["data"]["status"] == "no_data_for_date"
    assert _get(client, "/api/v1/ndvi", lat=40.0, lon=60.0).json()["data"]["status"] == "out_of_coverage"
    assert _get(client, "/api/v1/ndvi", bbox="41,61,40,60").json()["data"]["status"] == "out_of_coverage"
    assert _get(client, "/api/v1/ndvi", bbox=FULL, date="2020-01-01").json()["data"]["status"] == "no_data_for_date"


@requires_db
def test_lst_point_celsius_native_and_kelvin_converted(client):
    c = _get(client, "/api/v1/lst", lat=35.655, lon=51.355).json()["data"]  # latest = 2025-08-01 (Celsius tile)
    assert c["observation_date"] == "2025-08-01" and c["original_unit"] == "C"
    assert c["value"] == pytest.approx(26.0, abs=1e-2) and c["unit"] == "degC"
    k = _get(client, "/api/v1/lst", lat=35.655, lon=51.355, date="2025-06-01").json()["data"]
    assert k["original_unit"] == "K" and k["original_value"] == pytest.approx(302.0, abs=1e-2)
    assert k["value"] == pytest.approx(302.0 - 273.15, abs=1e-2)  # 28.85 degC


@requires_db
def test_lst_invalid_and_nodata_pixels(client):
    inv = _get(client, "/api/v1/lst", lat=35.695, lon=51.305, date="2025-06-01").json()["data"]  # raw 100 -> 2 K
    assert inv["status"] == "invalid_value" and inv["value"] is None
    nod = _get(client, "/api/v1/lst", lat=35.695, lon=51.315, date="2025-06-01").json()["data"]
    assert nod["status"] == "nodata"


@requires_db
def test_lst_area_statistics_in_celsius(client):
    k = _get(client, "/api/v1/lst", bbox=FULL, date="2025-06-01").json()["data"]
    s = k["statistics"]
    assert s["valid_pixel_count"] == 98
    assert s["mean"] == pytest.approx(29514 / 98 - 273.15, abs=1e-2)
    assert s["min"] == pytest.approx(292 - 273.15, abs=1e-2) and s["max"] == pytest.approx(310 - 273.15, abs=1e-2)
    assert k["original_unit"] == "K" and k["unit"] == "degC"
    c = _get(client, "/api/v1/lst", bbox=FULL, date="2025-08-01").json()["data"]["statistics"]
    assert c["mean"] == pytest.approx(25.5, abs=1e-2) and c["min"] == pytest.approx(21.0) and c["max"] == pytest.approx(30.0)


@requires_db
@pytest.mark.parametrize("path", ["/api/v1/ndvi", "/api/v1/lst"])
@pytest.mark.parametrize(
    "params, status, code",
    [
        ({}, 422, "VALIDATION_ERROR"),
        ({"lat": 35.6}, 422, "VALIDATION_ERROR"),
        ({"lat": 35.6, "lon": 51.3, "bbox": FULL}, 422, "VALIDATION_ERROR"),
        ({"lat": 95, "lon": 51.3}, 422, "VALIDATION_ERROR"),
        ({"lat": 35.6, "lon": 51.3, "date": "yesterday"}, 422, "VALIDATION_ERROR"),
        ({"bbox": "x,y"}, 400, "INVALID_BBOX"),
        ({"bbox": "40,55,35,50"}, 400, "BBOX_TOO_LARGE"),
    ],
)
def test_index_invalid_requests(client, path, params, status, code):
    r = _get(client, path, **params)
    assert r.status_code == status and r.json()["error"]["code"] == code


@requires_db
def test_index_missing_raster_table_reported_explicitly(client, monkeypatch):
    monkeypatch.setenv("DB_NDVI_RASTER_TABLE", "nope")
    monkeypatch.setenv("DB_LST_RASTER_TABLE", "nope2")
    _reload_all()
    for path in ("/api/v1/ndvi", "/api/v1/lst"):
        p = _get(client, path, lat=35.65, lon=51.32).json()["data"]
        a = _get(client, path, bbox=FULL).json()["data"]
        assert p["status"] == "no_data_source" and p["value"] is None
        assert a["status"] == "no_data_source" and a["statistics"] is None


@requires_db
def test_environment_block_for_context_with_partial_data(client, monkeypatch):
    from backend.services.environment_service import get_environment_at_point

    full = get_environment_at_point(35.655, 51.355)
    assert full["landcover"]["status"] == "ok" and full["landcover"]["landcover"]["class_code"] == 10
    assert full["ndvi"]["status"] == "ok" and full["lst"]["status"] == "ok"

    monkeypatch.setenv("DB_LST_RASTER_TABLE", "nope")
    _reload_all()
    part = get_environment_at_point(35.655, 51.355)
    assert part["lst"]["status"] == "no_data_source" and part["lst"]["value"] is None
    assert part["ndvi"]["status"] == "ok" and part["landcover"]["status"] == "ok"


@requires_db
def test_database_down_gives_503_without_leaking(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://secret_user:secret_pw@127.0.0.1:1/nodb")
    monkeypatch.setenv("DB_CONNECT_TIMEOUT", "1")
    monkeypatch.setenv("DB_POOL_TIMEOUT", "2")
    _reload_all()
    from backend.main import app

    c = TestClient(app)
    r = c.get("/api/v1/landcover", params={"lat": 35.6, "lon": 51.3})
    assert r.status_code == 503
    assert r.json()["error"]["code"] == "DATABASE_UNAVAILABLE"
    assert "secret" not in r.text and "127.0.0.1" not in r.text
    from backend.db import connection

    connection.close_pool()


@requires_db
def test_existing_routes_still_work(client):
    assert client.get("/api/v1/health").status_code == 200
    assert client.get("/api/v1/layers").status_code == 200
    assert client.get("/api/v1/layers/l_01/features").status_code == 200
    assert client.get("/api/v1/spatial/nearby", params={"lat": 35.68, "lng": 51.38, "radius": 1000}).status_code == 200
    assert client.get("/api/v1/layers/l_01/features", params={"bbox": "invalid"}).json()["error"]["code"] == "INVALID_BBOX"
    assert client.post("/api/v1/health").json()["error"]["code"] == "METHOD_NOT_ALLOWED"
