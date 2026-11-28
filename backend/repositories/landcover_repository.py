"""Read-only queries for land cover (vector polygons).

Limitation: this implementation expects a VECTOR land-cover table. If the
project ends up using the ESA WorldCover raster directly, the point lookup must
be replaced by a raster query (e.g. ST_Value) or the raster must first be
polygonized into this table. See docs/db/Database_Spatial_Report.md.
"""

from __future__ import annotations

from psycopg import Connection, sql

from config.settings import get_settings

from backend.db import get_connection
from backend.repositories._common import (
    clamp_page,
    get_geometry_srid,
    point_expr,
    table_ident,
    validate_lat_lon,
)

# Columns follow docs/data/Data_Schema_Report.md (table "Land Cover").
_FIELDS = ("land_cover_id", "class_code", "class_name", "source_name", "source_date")


def _select_fields() -> sql.Composable:
    return sql.SQL(", ").join(sql.Identifier(f) for f in _FIELDS)


def list_landcover(
    class_code: str | None = None,
    limit: int = 100,
    offset: int = 0,
) -> tuple[list[dict], int]:
    """Return ``(items, total)`` of land-cover records WITHOUT geometry
    (polygons can be huge; request them per feature if ever needed)."""
    s = get_settings()
    limit, offset = clamp_page(limit, offset)
    tbl = table_ident(s.db_schema, s.landcover_table)

    where = sql.SQL("")
    params: list = []
    if class_code is not None:
        where = sql.SQL(" WHERE class_code::text = %s")
        params.append(str(class_code))

    with get_connection() as conn:
        query = sql.SQL(
            "SELECT {fields} FROM {tbl}{where} ORDER BY land_cover_id LIMIT %s OFFSET %s"
        ).format(fields=_select_fields(), tbl=tbl, where=where)
        items = conn.execute(query, (*params, limit, offset)).fetchall()
        total = conn.execute(
            sql.SQL("SELECT COUNT(*) AS n FROM {}{}").format(tbl, where), tuple(params)
        ).fetchone()["n"]
    return items, int(total)


def find_landcover_at_point(lat: float, lon: float, conn: Connection | None = None) -> dict | None:
    """Return the land-cover record covering the point, or ``None``.

    Same boundary/tie-break rules as the neighborhood lookup
    (ST_Intersects, lowest land_cover_id wins).
    """
    validate_lat_lon(lat, lon)
    s = get_settings()

    def run(c: Connection) -> dict | None:
        srid = get_geometry_srid(c, s.db_schema, s.landcover_table, s.geom_column)
        query = sql.SQL(
            "SELECT {fields} FROM {tbl} "
            "WHERE ST_Intersects({geom}, {pt}) "
            "ORDER BY land_cover_id LIMIT 1"
        ).format(
            fields=_select_fields(),
            tbl=table_ident(s.db_schema, s.landcover_table),
            geom=sql.Identifier(s.geom_column),
            pt=point_expr(srid),
        )
        return c.execute(query, (lon, lat)).fetchone()

    if conn is not None:
        return run(conn)
    with get_connection() as c:
        return run(c)
