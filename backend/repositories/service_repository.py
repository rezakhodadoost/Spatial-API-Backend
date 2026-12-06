"""Read-only queries for urban services (points of interest)."""

from __future__ import annotations

from psycopg import sql

from config.settings import get_settings

from backend.db import get_connection
from backend.repositories._common import (
    clamp_page,
    geom_as_4326,
    get_geometry_srid,
    table_ident,
)

# Columns follow docs/data/Data_Schema_Report.md (table "Services").
_FIELDS = ("service_id", "name", "service_type", "category", "address", "area_id", "source_name")


def list_services(
    service_type: str | None = None,
    area_id: str | None = None,
    limit: int = 100,
    offset: int = 0,
) -> tuple[list[dict], int]:
    """Return ``(items, total)``; each item has ``longitude``/``latitude`` (WGS84)."""
    s = get_settings()
    limit, offset = clamp_page(limit, offset)
    tbl = table_ident(s.db_schema, s.services_table)

    conditions: list[sql.Composable] = []
    params: list = []
    if service_type is not None:
        conditions.append(sql.SQL("service_type = %s"))
        params.append(service_type)
    if area_id is not None:
        conditions.append(sql.SQL("area_id::text = %s"))
        params.append(str(area_id))
    where = sql.SQL(" WHERE ") + sql.SQL(" AND ").join(conditions) if conditions else sql.SQL("")

    with get_connection() as conn:
        srid = get_geometry_srid(conn, s.db_schema, s.services_table, s.geom_column)
        geom4326 = geom_as_4326(s.geom_column, srid)
        query = sql.SQL(
            "SELECT {fields}, ST_X({g}) AS longitude, ST_Y({g}) AS latitude "
            "FROM {tbl}{where} ORDER BY service_id LIMIT %s OFFSET %s"
        ).format(
            fields=sql.SQL(", ").join(sql.Identifier(f) for f in _FIELDS),
            g=geom4326,
            tbl=tbl,
            where=where,
        )
        items = conn.execute(query, (*params, limit, offset)).fetchall()
        total = conn.execute(
            sql.SQL("SELECT COUNT(*) AS n FROM {}{}").format(tbl, where), tuple(params)
        ).fetchone()["n"]
    return items, int(total)
