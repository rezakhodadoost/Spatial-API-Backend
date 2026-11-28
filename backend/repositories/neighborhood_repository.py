"""Read-only queries for neighborhoods (areas)."""

from __future__ import annotations

from psycopg import Connection, sql

from config.settings import get_settings

from backend.db import get_connection
from backend.repositories._common import (
    clamp_page,
    geom_as_4326,
    get_geometry_srid,
    point_expr,
    table_ident,
    validate_lat_lon,
)

# Columns follow docs/data/Data_Schema_Report.md (table "Areas").
_FIELDS = ("area_id", "name", "area_code", "area_size", "area_unit", "source_name")


def _select_fields() -> sql.Composable:
    return sql.SQL(", ").join(sql.Identifier(f) for f in _FIELDS)


def list_neighborhoods(
    limit: int = 100,
    offset: int = 0,
    include_geometry: bool = False,
) -> tuple[list[dict], int]:
    """Return ``(items, total)`` ordered by area_id (stable pagination)."""
    s = get_settings()
    limit, offset = clamp_page(limit, offset)
    tbl = table_ident(s.db_schema, s.neighborhoods_table)

    with get_connection() as conn:
        geom_sql = sql.SQL("")
        if include_geometry:
            srid = get_geometry_srid(conn, s.db_schema, s.neighborhoods_table, s.geom_column)
            geom_sql = sql.SQL(", ST_AsGeoJSON({})::jsonb AS geometry").format(
                geom_as_4326(s.geom_column, srid)
            )
        query = sql.SQL(
            "SELECT {fields}{geom} FROM {tbl} ORDER BY area_id LIMIT %s OFFSET %s"
        ).format(fields=_select_fields(), geom=geom_sql, tbl=tbl)
        items = conn.execute(query, (limit, offset)).fetchall()
        total = conn.execute(sql.SQL("SELECT COUNT(*) AS n FROM {}").format(tbl)).fetchone()["n"]
    return items, int(total)


def get_neighborhood(area_id: str, include_geometry: bool = True) -> dict | None:
    s = get_settings()
    tbl = table_ident(s.db_schema, s.neighborhoods_table)
    with get_connection() as conn:
        geom_sql = sql.SQL("")
        if include_geometry:
            srid = get_geometry_srid(conn, s.db_schema, s.neighborhoods_table, s.geom_column)
            geom_sql = sql.SQL(", ST_AsGeoJSON({})::jsonb AS geometry").format(
                geom_as_4326(s.geom_column, srid)
            )
        query = sql.SQL("SELECT {fields}{geom} FROM {tbl} WHERE area_id::text = %s").format(
            fields=_select_fields(), geom=geom_sql, tbl=tbl
        )
        return conn.execute(query, (str(area_id),)).fetchone()


def find_neighborhood_at_point(lat: float, lon: float, conn: Connection | None = None) -> dict | None:
    """Return the neighborhood that contains the point, or ``None``.

    Spatial rule (see docs/db/Database_Spatial_Report.md):
    * ST_Intersects is used, so a point lying exactly ON a boundary counts as
      inside (ST_Contains would exclude boundary points).
    * If a boundary point touches several polygons, the lowest area_id wins,
      which makes the answer deterministic.
    * The point is transformed to the table's SRID (not the other way round)
      so the spatial index stays usable.
    """
    validate_lat_lon(lat, lon)
    s = get_settings()

    def run(c: Connection) -> dict | None:
        srid = get_geometry_srid(c, s.db_schema, s.neighborhoods_table, s.geom_column)
        query = sql.SQL(
            "SELECT {fields} FROM {tbl} "
            "WHERE ST_Intersects({geom}, {pt}) "
            "ORDER BY area_id LIMIT 1"
        ).format(
            fields=_select_fields(),
            tbl=table_ident(s.db_schema, s.neighborhoods_table),
            geom=sql.Identifier(s.geom_column),
            pt=point_expr(srid),
        )
        return c.execute(query, (lon, lat)).fetchone()

    if conn is not None:
        return run(conn)
    with get_connection() as c:
        return run(c)
