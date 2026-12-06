"""Shared helpers for the repository (query) layer.

All SQL values are passed as bound parameters. Table and column names come
from validated settings and are composed with ``psycopg.sql.Identifier``, so no
user input is ever concatenated into SQL text.
"""

from __future__ import annotations

import math
import threading

from psycopg import Connection, sql

from backend.db.exceptions import DatabaseQueryError

API_SRID = 4326  # Coordinates received/returned by the API are WGS84 lon/lat.

_srid_cache: dict[tuple[str, str, str], int] = {}
_srid_lock = threading.Lock()


def table_ident(schema: str, table: str) -> sql.Composable:
    return sql.SQL("{}.{}").format(sql.Identifier(schema), sql.Identifier(table))


def validate_lat_lon(lat: float, lon: float) -> None:
    """Defence in depth: the router validates too, but the DB layer must not
    trust its caller (NaN/inf would otherwise reach PostGIS)."""
    for name, value, bound in (("lat", lat, 90.0), ("lon", lon, 180.0)):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"{name} must be a number.")
        if not math.isfinite(value) or not -bound <= value <= bound:
            raise ValueError(f"{name} must be between -{bound:g} and {bound:g}.")


def clamp_page(limit: int, offset: int, max_limit: int = 1000) -> tuple[int, int]:
    limit = max(1, min(int(limit), max_limit))
    offset = max(0, int(offset))
    return limit, offset


def get_geometry_srid(conn: Connection, schema: str, table: str, column: str) -> int:
    """Return the SRID of a geometry column (cached per process).

    Uses PostGIS metadata first (typed column, e.g. geometry(Polygon, 32639)),
    and falls back to inspecting one stored geometry for untyped columns.
    """
    key = (schema, table, column)
    with _srid_lock:
        cached = _srid_cache.get(key)
    if cached is not None:
        return cached

    srid = 0
    row = conn.execute(
        "SELECT srid FROM geometry_columns "
        "WHERE f_table_schema = %s AND f_table_name = %s AND f_geometry_column = %s",
        (schema, table, column),
    ).fetchone()
    if row:
        srid = int(row["srid"] or 0)

    if srid == 0:
        row = conn.execute(
            sql.SQL("SELECT ST_SRID({col}) AS srid FROM {tbl} WHERE {col} IS NOT NULL LIMIT 1").format(
                col=sql.Identifier(column), tbl=table_ident(schema, table)
            )
        ).fetchone()
        if row:
            srid = int(row["srid"] or 0)

    if srid == 0:
        # Unknown SRID: refuse to guess. Spatial results would silently be wrong.
        raise DatabaseQueryError("Geometry SRID is unknown for the requested layer.")

    with _srid_lock:
        _srid_cache[key] = srid
    return srid


def clear_srid_cache() -> None:
    with _srid_lock:
        _srid_cache.clear()


def point_expr(srid: int) -> sql.Composable:
    """SQL expression for the input point (params: lon, lat) in the layer SRID."""
    base = sql.SQL("ST_SetSRID(ST_MakePoint(%s, %s), {})").format(sql.Literal(API_SRID))
    if srid == API_SRID:
        return base
    return sql.SQL("ST_Transform({}, {})").format(base, sql.Literal(srid))


def geom_as_4326(column: str, srid: int) -> sql.Composable:
    """Expression returning a layer geometry in EPSG:4326 (for GeoJSON output)."""
    col = sql.Identifier(column)
    if srid == API_SRID:
        return col
    return sql.SQL("ST_Transform({}, {})").format(col, sql.Literal(API_SRID))


def table_exists(conn: Connection, schema: str, table: str) -> bool:
    row = conn.execute(
        "SELECT to_regclass(%s) IS NOT NULL AS present",
        (f'"{schema}"."{table}"',),
    ).fetchone()
    return bool(row and row["present"])


def get_raster_srid(conn: Connection, schema: str, table: str, column: str) -> int:
    """SRID of a raster column (cached). One CRS per raster table is assumed."""
    key = (schema, table, column)
    with _srid_lock:
        cached = _srid_cache.get(key)
    if cached is not None:
        return cached

    srid = 0
    row = conn.execute(
        "SELECT srid FROM raster_columns "
        "WHERE r_table_schema = %s AND r_table_name = %s AND r_raster_column = %s",
        (schema, table, column),
    ).fetchone()
    if row:
        srid = int(row["srid"] or 0)
    if srid == 0:
        row = conn.execute(
            sql.SQL("SELECT ST_SRID({c}) AS srid FROM {t} WHERE {c} IS NOT NULL LIMIT 1").format(
                c=sql.Identifier(column), t=table_ident(schema, table)
            )
        ).fetchone()
        if row:
            srid = int(row["srid"] or 0)
    if srid == 0:
        raise DatabaseQueryError("Raster SRID is unknown for the requested layer.")

    with _srid_lock:
        _srid_cache[key] = srid
    return srid


def bbox_expr(srid: int) -> sql.Composable:
    """Envelope expression in the layer SRID (params: min_lon, min_lat, max_lon, max_lat)."""
    base = sql.SQL("ST_MakeEnvelope(%s, %s, %s, %s, {})").format(sql.Literal(API_SRID))
    if srid == API_SRID:
        return base
    return sql.SQL("ST_Transform({}, {})").format(base, sql.Literal(srid))


def date_clause(column: str, flt) -> tuple[sql.Composable, list]:
    """Return (" AND col >= %s AND col <= %s", params) for an inclusive window."""
    if flt is None or not flt.active:
        return sql.SQL(""), []
    parts, params = [], []
    if flt.start is not None:
        parts.append(sql.SQL(" AND {} >= %s").format(sql.Identifier(column)))
        params.append(flt.start)
    if flt.end is not None:
        parts.append(sql.SQL(" AND {} <= %s").format(sql.Identifier(column)))
        params.append(flt.end)
    return sql.Composed(parts), params


def table_has_rows(conn: Connection, schema: str, table: str) -> bool:
    row = conn.execute(
        sql.SQL("SELECT EXISTS (SELECT 1 FROM {}) AS present").format(table_ident(schema, table))
    ).fetchone()
    return bool(row and row["present"])
