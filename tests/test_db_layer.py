"""Tests for the database/repository layer.

* Unit tests (no database needed): settings validation, error translation.
* Integration tests: run only when TEST_DATABASE_URL points to a THROWAWAY
  PostGIS database. Each run creates its own temporary schema and drops it.
"""

from __future__ import annotations

import importlib
import os
import uuid
from pathlib import Path

import psycopg
import pytest

SQL_DIR = Path(__file__).resolve().parent.parent / "sql"
TEST_URL = os.getenv("TEST_DATABASE_URL")

requires_db = pytest.mark.skipif(not TEST_URL, reason="TEST_DATABASE_URL is not set")


def _reload_all():
    """Reset cached settings, pool and SRID cache after env changes."""
    from backend.db import connection
    from backend.repositories import _common
    from config import settings

    connection.close_pool()
    settings.reset_settings_cache()
    _common.clear_srid_cache()
    importlib.reload(connection)


# ----------------------------------------------------------------- unit tests

def test_settings_reject_bad_identifier(monkeypatch):
    from config import settings

    monkeypatch.setenv("DB_NEIGHBORHOODS_TABLE", "x; DROP TABLE y")
    settings.reset_settings_cache()
    with pytest.raises(settings.ConfigError):
        settings.get_settings()
    monkeypatch.delenv("DB_NEIGHBORHOODS_TABLE")
    settings.reset_settings_cache()


def test_not_configured_database(monkeypatch):
    from backend.db import connection

    for var in ("DATABASE_URL", "DB_NAME", "DB_USER"):
        monkeypatch.delenv(var, raising=False)
    # Make sure a local .env cannot re-introduce values during this test.
    monkeypatch.setenv("DB_NAME", "")
    monkeypatch.setenv("DB_USER", "")
    _reload_all()
    from backend.db import connection as conn_mod

    assert conn_mod.check_database()["status"] == "not_configured"
    conn_mod.close_pool()


def test_unreachable_database_is_translated_and_leaks_nothing(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://secret_user:secret_pw@127.0.0.1:1/nodb")
    monkeypatch.setenv("DB_CONNECT_TIMEOUT", "1")
    monkeypatch.setenv("DB_POOL_TIMEOUT", "2")
    _reload_all()
    from backend.db import connection as conn_mod
    from backend.db.exceptions import DatabaseUnavailableError

    with pytest.raises(DatabaseUnavailableError) as info:
        with conn_mod.get_connection():
            pass
    message = str(info.value)
    assert "secret" not in message and "127.0.0.1" not in message
    assert conn_mod.check_database()["status"] == "down"
    conn_mod.close_pool()


@pytest.mark.parametrize(
    "lat, lon",
    [(91, 0), (-90.0001, 0), (0, 180.5), (0, -181), (float("nan"), 0), (0, float("inf"))],
)
def test_validate_lat_lon_rejects_out_of_range(lat, lon):
    from backend.repositories._common import validate_lat_lon

    with pytest.raises(ValueError):
        validate_lat_lon(lat, lon)


@pytest.mark.parametrize("lat, lon", [(90, 180), (-90, -180), (0, 0), (35.65, 51.35)])
def test_validate_lat_lon_accepts_boundaries(lat, lon):
    from backend.repositories._common import validate_lat_lon

    validate_lat_lon(lat, lon)


# ---------------------------------------------------------- integration tests

@pytest.fixture(scope="module")
def db_schema():
    """Temporary schema with reference tables + synthetic fixtures."""
    if not TEST_URL:
        pytest.skip("TEST_DATABASE_URL is not set")

    name = f"t_{uuid.uuid4().hex[:10]}"
    with psycopg.connect(TEST_URL, autocommit=True) as admin:
        admin.execute("CREATE EXTENSION IF NOT EXISTS postgis")
        admin.execute(f'CREATE SCHEMA "{name}"')
        admin.execute(f'SET search_path TO "{name}", public')
        admin.execute((SQL_DIR / "schema.sql").read_text(encoding="utf-8"))
        admin.execute((SQL_DIR / "sample_data_TEST_ONLY.sql").read_text(encoding="utf-8"))
    yield name
    with psycopg.connect(TEST_URL, autocommit=True) as admin:
        admin.execute(f'DROP SCHEMA "{name}" CASCADE')


@pytest.fixture()
def repo(db_schema, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", TEST_URL)
    monkeypatch.setenv("DB_SCHEMA", db_schema)
    for var in ("DB_NEIGHBORHOODS_TABLE", "DB_LANDCOVER_TABLE", "DB_SERVICES_TABLE", "DB_NDVI_TABLE", "DB_LST_TABLE"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setenv("DB_POOL_MAX_SIZE", "3")
    _reload_all()
    import backend.repositories as repositories

    yield repositories
    from backend.db import connection

    connection.close_pool()


@requires_db
def test_health_probe(repo):
    from backend.db import check_database

    status = check_database()
    assert status["status"] == "up"
    assert status["postgis"]


@requires_db
def test_list_neighborhoods(repo):
    items, total = repo.list_neighborhoods(limit=1, offset=0)
    assert total == 2 and len(items) == 1
    assert items[0]["area_id"] == 1
    assert "geometry" not in items[0]

    items, _ = repo.list_neighborhoods(include_geometry=True)
    assert items[0]["geometry"]["type"] == "MultiPolygon"

    items, total = repo.list_neighborhoods(limit=10, offset=50)
    assert items == [] and total == 2


@requires_db
def test_get_neighborhood(repo):
    assert repo.get_neighborhood("2")["name"] == "Test Neighborhood B"
    assert repo.get_neighborhood("999") is None


@requires_db
def test_list_services_filters_and_coordinates(repo):
    items, total = repo.list_services()
    assert total == 3
    hospital, _ = repo.list_services(service_type="hospital")
    assert [i["name"] for i in hospital] == ["Test Hospital"]
    assert hospital[0]["longitude"] == pytest.approx(51.35)
    assert hospital[0]["latitude"] == pytest.approx(35.65)
    _, total_b = repo.list_services(area_id="2")
    assert total_b == 2
    none, total_none = repo.list_services(service_type="airport")
    assert none == [] and total_none == 0


@requires_db
def test_sql_injection_in_filters_is_inert(repo):
    items, total = repo.list_services(service_type="hospital' OR '1'='1")
    assert items == [] and total == 0
    # Table is still intact afterwards.
    assert repo.list_services()[1] == 3


@requires_db
def test_list_landcover(repo):
    items, total = repo.list_landcover()
    assert total == 2 and "geom" not in items[0]
    only, total = repo.list_landcover(class_code="10")
    assert total == 1 and only[0]["class_name"] == "Tree cover"


@requires_db
def test_point_inside_neighborhood_and_landcover(repo):
    ctx = repo.get_context(lat=35.65, lon=51.35)
    assert ctx["neighborhood"]["area_id"] == 1
    assert ctx["landcover"]["class_code"] == 50
    assert ctx["layers"]["neighborhood"] == "ok"


@requires_db
def test_point_in_second_polygon(repo):
    ctx = repo.get_context(lat=35.65, lon=51.48)
    assert ctx["neighborhood"]["area_id"] == 2
    assert ctx["landcover"]["class_code"] == 10


@requires_db
def test_point_on_shared_boundary_is_deterministic(repo):
    # lon=51.40 is the border of neighborhoods 1 and 2 -> lowest area_id wins.
    for _ in range(3):
        assert repo.find_neighborhood_at_point(35.65, 51.40)["area_id"] == 1
    # lon=51.45 is the border of the two land-cover polygons -> lowest id wins.
    assert repo.find_landcover_at_point(35.65, 51.45)["land_cover_id"] == 1


@requires_db
def test_point_on_outer_edge_counts_as_inside(repo):
    assert repo.find_neighborhood_at_point(35.60, 51.30)["area_id"] == 1  # corner


@requires_db
def test_point_outside_everything(repo):
    ctx = repo.get_context(lat=40.0, lon=60.0)
    assert ctx["neighborhood"] is None and ctx["landcover"] is None
    assert ctx["layers"]["neighborhood"] == "no_match"


@requires_db
def test_extreme_valid_coordinates_do_not_crash(repo):
    for lat, lon in ((90, 180), (-90, -180), (0, 0)):
        ctx = repo.get_context(lat=lat, lon=lon)
        assert ctx["neighborhood"] is None


@requires_db
def test_invalid_coordinates_raise_value_error(repo):
    with pytest.raises(ValueError):
        repo.get_context(lat=91, lon=0)
    with pytest.raises(ValueError):
        repo.find_neighborhood_at_point(0, 181)


@requires_db
def test_ndvi_lst_absent_returns_none_not_fake_values(repo):
    ctx = repo.get_context(lat=35.65, lon=51.35)
    assert ctx["ndvi"] is None and ctx["lst"] is None
    assert ctx["layers"]["ndvi"] == "no_data_source"
    assert ctx["layers"]["lst"] == "no_data_source"


@requires_db
def test_ndvi_lst_summary_when_zonal_tables_exist(repo, db_schema):
    with psycopg.connect(TEST_URL, autocommit=True) as admin:
        admin.execute(f'SET search_path TO "{db_schema}", public')
        admin.execute((SQL_DIR / "schema_zonal_optional.sql").read_text(encoding="utf-8"))
        # Synthetic fixture values: exist ONLY inside this temporary test schema.
        admin.execute(
            "INSERT INTO ndvi_zonal_stats VALUES "
            "(1, '2025-06-01', 0.31, 0.05, 0.62, 100, 'TEST_FIXTURE'), "
            "(1, '2025-07-01', 0.35, 0.07, 0.66, 100, 'TEST_FIXTURE')"
        )
    ctx = repo.get_context(lat=35.65, lon=51.35)
    assert ctx["ndvi"]["mean_value"] == pytest.approx(0.35)  # latest observation
    assert ctx["layers"]["ndvi"] == "ok"
    assert ctx["lst"] is None and ctx["layers"]["lst"] == "no_match"
    # Point outside any neighborhood: zonal lookup is skipped, not guessed.
    out = repo.get_context(lat=40.0, lon=60.0)
    assert out["layers"]["ndvi"] == "skipped"


@requires_db
def test_projected_layer_srid_is_transformed(db_schema, monkeypatch):
    """Landcover stored in UTM 39N (EPSG:32639) must still match WGS84 input."""
    with psycopg.connect(TEST_URL, autocommit=True) as admin:
        admin.execute(f'SET search_path TO "{db_schema}", public')
        admin.execute(
            "CREATE TABLE landcover_utm AS SELECT land_cover_id, class_code, class_name, source_name, "
            "source_date, ST_Transform(geom, 32639)::geometry(MultiPolygon, 32639) AS geom FROM landcover"
        )
        admin.execute("CREATE INDEX ON landcover_utm USING GIST (geom)")
    monkeypatch.setenv("DATABASE_URL", TEST_URL)
    monkeypatch.setenv("DB_SCHEMA", db_schema)
    monkeypatch.setenv("DB_LANDCOVER_TABLE", "landcover_utm")
    _reload_all()
    from backend.db import connection
    from backend.repositories import find_landcover_at_point
    from backend.repositories._common import get_geometry_srid

    try:
        assert find_landcover_at_point(35.65, 51.35)["class_code"] == 50
        assert find_landcover_at_point(35.65, 51.48)["class_code"] == 10
        assert find_landcover_at_point(40.0, 60.0) is None
        with connection.get_connection() as conn:
            assert get_geometry_srid(conn, db_schema, "landcover_utm", "geom") == 32639
    finally:
        connection.close_pool()


@requires_db
def test_connections_are_returned_to_pool(repo):
    from backend.db import connection

    for _ in range(25):  # far more calls than DB_POOL_MAX_SIZE=3
        repo.get_context(lat=35.65, lon=51.35)
    pool = connection.init_pool()
    stats = pool.get_stats()
    assert stats["pool_size"] <= 3
    assert stats.get("requests_errors", 0) == 0


@requires_db
def test_connections_are_read_only(repo):
    from backend.db import get_connection
    from backend.db.exceptions import DatabaseQueryError

    with pytest.raises(DatabaseQueryError):
        with get_connection() as conn:
            conn.execute("CREATE TABLE should_fail (x int)")


@requires_db
def test_missing_table_gives_controlled_error(repo, monkeypatch):
    monkeypatch.setenv("DB_SERVICES_TABLE", "no_such_table")
    from config.settings import reset_settings_cache

    reset_settings_cache()
    from backend.db.exceptions import DatabaseQueryError

    with pytest.raises(DatabaseQueryError) as info:
        repo.list_services()
    assert "no_such_table" not in str(info.value)  # no internal details leaked
