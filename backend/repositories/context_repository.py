"""Spatial context lookup for a coordinate (GET /context?lat=&lon=).

Returns plain dictionaries; Pydantic response models are the router's job.

NDVI / LST
----------
Real NDVI/LST data is NOT part of this repository (they exist only as plans in
docs/data/Data_Resources_Report.md). A summary is therefore returned ONLY when
an optional zonal-statistics table exists AND has a row for the neighborhood.
Otherwise the value is ``None`` and ``layers.<name>`` explains why. Nothing is
ever fabricated.

Expected optional tables (proposal, see docs/db/schema.sql):
    ndvi_zonal_stats(area_id, observation_date, mean_value, min_value,
                     max_value, pixel_count, source_name)
    lst_zonal_stats (same columns + temperature_unit)
"""

from __future__ import annotations

from psycopg import Connection, sql

from config.settings import get_settings

from backend.db import get_connection
from backend.repositories._common import table_exists, table_ident, validate_lat_lon
from backend.repositories.landcover_repository import find_landcover_at_point
from backend.repositories.neighborhood_repository import find_neighborhood_at_point

# Layer status values reported in ``layers``.
STATUS_OK = "ok"
STATUS_NO_MATCH = "no_match"          # table exists, nothing at this point
STATUS_NO_DATA_SOURCE = "no_data_source"  # table/data does not exist yet
STATUS_SKIPPED = "skipped"            # depends on a neighborhood that was not found


def _latest_zonal_summary(conn: Connection, table: str, area_id, with_unit: bool) -> dict | None:
    s = get_settings()
    unit_sql = sql.SQL(", temperature_unit") if with_unit else sql.SQL("")
    query = sql.SQL(
        "SELECT observation_date, mean_value, min_value, max_value, pixel_count, "
        "source_name{unit} FROM {tbl} WHERE area_id::text = %s "
        "ORDER BY observation_date DESC LIMIT 1"
    ).format(unit=unit_sql, tbl=table_ident(s.db_schema, table))
    return conn.execute(query, (str(area_id),)).fetchone()


def get_context(lat: float, lon: float) -> dict:
    """Collect neighborhood, land cover and (if real) NDVI/LST for a point.

    All lookups share one pooled connection / one read-only transaction.
    """
    validate_lat_lon(lat, lon)
    s = get_settings()

    with get_connection() as conn:
        neighborhood = find_neighborhood_at_point(lat, lon, conn=conn)
        landcover = find_landcover_at_point(lat, lon, conn=conn)

        layers = {
            "neighborhood": STATUS_OK if neighborhood else STATUS_NO_MATCH,
            "landcover": STATUS_OK if landcover else STATUS_NO_MATCH,
        }

        summaries: dict[str, dict | None] = {"ndvi": None, "lst": None}
        for name, table, with_unit in (
            ("ndvi", s.ndvi_table, False),
            ("lst", s.lst_table, True),
        ):
            if not table_exists(conn, s.db_schema, table):
                layers[name] = STATUS_NO_DATA_SOURCE
            elif neighborhood is None:
                layers[name] = STATUS_SKIPPED
            else:
                row = _latest_zonal_summary(conn, table, neighborhood["area_id"], with_unit)
                summaries[name] = row
                layers[name] = STATUS_OK if row else STATUS_NO_MATCH

    return {
        "point": {"lat": lat, "lon": lon},
        "neighborhood": neighborhood,
        "landcover": landcover,
        "ndvi": summaries["ndvi"],
        "lst": summaries["lst"],
        "layers": layers,
    }
