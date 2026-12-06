"""NDVI and LST raster queries (point value and bbox statistics).

Method summary (details: docs/spatial/Task4_Landcover_NDVI_LST.md)
-------------------------------------------------------------------
* Point  : value of the pixel containing the point, from the LATEST observation
           that matches the date filter. It is a pixel value, NOT an area mean.
* Area   : mean/min/max/valid_pixel_count of all valid pixels inside the bbox,
           from the latest matching observation date (tiles of that date only).
* Valid  : pixels outside the physical range are treated as invalid (NoData):
           NDVI in [-1, 1]; LST in [-90, 90] degrees Celsius.
* Scale  : physical = pixel * scale_factor + add_offset (per tile row).
* Units  : NDVI is dimensionless. LST is reported in Celsius (Kelvin tiles are
           converted by subtracting 273.15).
"""

from __future__ import annotations

from psycopg import Connection, sql

from config.settings import get_settings

from backend.db import DataIntegrityError, get_connection
from backend.repositories._common import (
    bbox_expr,
    date_clause,
    get_raster_srid,
    point_expr,
    table_exists,
    table_has_rows,
    table_ident,
    validate_lat_lon,
)
from backend.repositories._types import BBox, DateFilter

STATE_OK = "ok"
STATE_NODATA = "nodata"
STATE_INVALID_VALUE = "invalid_value"
STATE_OUT_OF_COVERAGE = "out_of_coverage"
STATE_NO_DATA_FOR_DATE = "no_data_for_date"
STATE_NO_DATA_SOURCE = "no_data_source"

KELVIN_OFFSET = 273.15

# Physical validity ranges (NDVI unitless, LST in Celsius).
KINDS = {
    "ndvi": {"table_attr": "ndvi_raster_table", "has_unit": False, "lo": -1.0, "hi": 1.0},
    "lst": {"table_attr": "lst_raster_table", "has_unit": True, "lo": -90.0, "hi": 90.0},
}


def _cfg(kind: str):
    if kind not in KINDS:
        raise ValueError("kind must be 'ndvi' or 'lst'.")
    s = get_settings()
    cfg = KINDS[kind]
    table = getattr(s, cfg["table_attr"])
    return s, cfg, table


def _to_celsius_or_physical(raw: float, scale: float, offset: float, unit: str | None) -> float:
    value = raw * scale + offset
    if unit == "K":
        value -= KELVIN_OFFSET
    return value


def _meta_cols(cfg) -> sql.Composable:
    cols = "observation_date, source_name, scale_factor, add_offset"
    if cfg["has_unit"]:
        cols += ", value_unit"
    return sql.SQL(cols)


def _empty_state(conn, s, table, cfg, geom, geom_params, flt) -> str:
    if not table_has_rows(conn, s.db_schema, table):
        return STATE_NO_DATA_SOURCE
    tbl = table_ident(s.db_schema, table)
    r = sql.Identifier(s.raster_column)
    base = sql.SQL(
        "SELECT EXISTS (SELECT 1 FROM {t} WHERE ST_ConvexHull({r}) && {g} AND ST_Intersects({r}, {g}){d}) AS e"
    )
    anywhere = conn.execute(base.format(t=tbl, r=r, g=geom, d=sql.SQL("")), geom_params + geom_params).fetchone()["e"]
    if not anywhere:
        return STATE_OUT_OF_COVERAGE
    if flt is not None and flt.active:
        dclause, dparams = date_clause("observation_date", flt)
        ok = conn.execute(base.format(t=tbl, r=r, g=geom, d=dclause), geom_params + geom_params + dparams).fetchone()["e"]
        if not ok:
            return STATE_NO_DATA_FOR_DATE
    return STATE_NODATA


def lookup_point(kind: str, lat: float, lon: float, flt: DateFilter | None = None) -> dict:
    """Value at a point from the latest matching observation.

    Returns a dict with ``state`` and, when a tile was found, the physical
    ``value`` (NDVI, or LST in Celsius), ``raw_value``/``original_unit`` and
    observation metadata.
    """
    validate_lat_lon(lat, lon)
    s, cfg, table = _cfg(kind)
    tbl = table_ident(s.db_schema, table)
    rast = sql.Identifier(s.raster_column)

    with get_connection() as conn:
        if not table_exists(conn, s.db_schema, table):
            return {"state": STATE_NO_DATA_SOURCE}
        srid = get_raster_srid(conn, s.db_schema, table, s.raster_column)
        pt = point_expr(srid)
        dclause, dparams = date_clause("observation_date", flt)

        query = sql.SQL(
            "SELECT {meta}, ST_Value({r}, 1, {pt}) AS raw_value, "
            "ST_PixelWidth({r}) AS pixel_size_x, ST_PixelHeight({r}) AS pixel_size_y "
            "FROM {t} WHERE ST_ConvexHull({r}) && {pt} AND ST_Intersects({r}, {pt}){d} "
            "ORDER BY observation_date DESC, rid LIMIT 1"
        ).format(meta=_meta_cols(cfg), r=rast, pt=pt, t=tbl, d=dclause)
        row = conn.execute(query, [lon, lat, lon, lat, lon, lat, *dparams]).fetchone()

        if row is None:
            return {"state": _empty_state(conn, s, table, cfg, pt, [lon, lat], flt)}

    unit = row.get("value_unit")
    base = {
        "observation_date": row["observation_date"],
        "source_name": row["source_name"],
        "original_unit": unit,
        "pixel_size_x": row["pixel_size_x"],
        "pixel_size_y": abs(row["pixel_size_y"]),
        "crs": f"EPSG:{srid}",
    }
    raw = row["raw_value"]
    if raw is None:
        return {**base, "state": STATE_NODATA}

    value = _to_celsius_or_physical(raw, row["scale_factor"], row["add_offset"], unit)
    if not (cfg["lo"] <= value <= cfg["hi"]):
        return {**base, "state": STATE_INVALID_VALUE}

    return {
        **base,
        "state": STATE_OK,
        "value": value,
        "original_value": row["scale_factor"] * raw + row["add_offset"] if unit else None,
    }


def bbox_statistics(kind: str, bbox: BBox, flt: DateFilter | None = None) -> dict:
    """Mean/min/max/count of valid pixels in ``bbox`` for the latest matching date."""
    s, cfg, table = _cfg(kind)
    tbl = table_ident(s.db_schema, table)
    rast = sql.Identifier(s.raster_column)
    bparams = [bbox.min_lon, bbox.min_lat, bbox.max_lon, bbox.max_lat]

    with get_connection() as conn:
        if not table_exists(conn, s.db_schema, table):
            return {"state": STATE_NO_DATA_SOURCE}
        srid = get_raster_srid(conn, s.db_schema, table, s.raster_column)
        bb = bbox_expr(srid)
        dclause, dparams = date_clause("observation_date", flt)

        latest = conn.execute(
            sql.SQL(
                "SELECT MAX(observation_date) AS d FROM {t} "
                "WHERE ST_ConvexHull({r}) && {g} AND ST_Intersects({r}, {g}){dc}"
            ).format(t=tbl, r=rast, g=bb, dc=dclause),
            bparams + bparams + dparams,
        ).fetchone()["d"]

        if latest is None:
            return {"state": _empty_state(conn, s, table, cfg, bb, bparams, flt)}

        sel = conn.execute(
            sql.SQL(
                "SELECT DISTINCT source_name, scale_factor, add_offset{u} FROM {t} "
                "WHERE ST_ConvexHull({r}) && {g} AND ST_Intersects({r}, {g}) AND observation_date = %s"
            ).format(u=sql.SQL(", value_unit") if cfg["has_unit"] else sql.SQL(""), t=tbl, r=rast, g=bb),
            bparams + bparams + [latest],
        ).fetchall()
        combos = {(r["scale_factor"], r["add_offset"], r.get("value_unit")) for r in sel}
        if len(combos) != 1:
            # Mixing scales/units inside one observation would make the mean meaningless.
            raise DataIntegrityError("Inconsistent raster metadata within one observation.")
        scale, offset, unit = next(iter(combos))
        sources = sorted({r["source_name"] for r in sel})

        # Valid raw range: (lo - offset [+273.15]) / scale  ..  (hi - offset [+273.15]) / scale
        raw_lo = (cfg["lo"] + (KELVIN_OFFSET if unit == "K" else 0.0) - offset) / scale
        raw_hi = (cfg["hi"] + (KELVIN_OFFSET if unit == "K" else 0.0) - offset) / scale
        # NOTE: ST_MapAlgebra substitutes -9999 for masked pixels but keeps the INPUT band's
        # NoData flag, so the output NoData value must be set explicitly (see ST_SetBandNoDataValue).
        expr = f"CASE WHEN [rast.val] >= {raw_lo!r} AND [rast.val] <= {raw_hi!r} THEN [rast.val] ELSE NULL END"

        stats = conn.execute(
            sql.SQL(
                "SELECT (st).count AS n, (st).mean AS mean, (st).min AS min, (st).max AS max FROM ("
                "  SELECT ST_SummaryStatsAgg(m, 1, true) AS st FROM ("
                "    SELECT ST_SetBandNoDataValue("
                "      ST_MapAlgebra(ST_Clip({r}, 1, {g}, true), 1, '32BF', %s, -9999), 1, -9999) AS m "
                "    FROM {t} WHERE ST_ConvexHull({r}) && {g} AND ST_Intersects({r}, {g}) AND observation_date = %s"
                "  ) tiles"
                ") agg"
            ).format(r=rast, g=bb, t=tbl),
            bparams + [expr] + bparams + bparams + [latest],
        ).fetchone()

    base = {
        "observation_date": latest,
        "source_names": sources,
        "original_unit": unit,
        "crs": f"EPSG:{srid}",
    }
    if not stats or not stats["n"]:
        return {**base, "state": STATE_NODATA, "valid_pixel_count": 0}

    def conv(v):
        return _to_celsius_or_physical(v, scale, offset, unit)

    return {
        **base,
        "state": STATE_OK,
        "valid_pixel_count": int(stats["n"]),
        "mean": conv(stats["mean"]),
        "min": conv(stats["min"]),
        "max": conv(stats["max"]),
    }
