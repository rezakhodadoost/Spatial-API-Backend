"""Raster land-cover queries (point lookup, area polygonization, class legend).

Data model (see sql/schema_raster.sql)
--------------------------------------
* ``landcover_raster``  tiles, band 1 = class pixel value, NoData defined.
* ``landcover_classes`` legend: class_code, pixel_value, name, description.

Point rule : the value of the pixel that contains the point (never an average).
Area rule  : the raster is clipped to the bbox and polygonized (one polygon per
             connected region of equal value); NoData pixels produce no polygon.
Ordering   : (pixel value, tile id, top edge, left edge, geometry hash), a total
             order, so limit/offset pages never repeat or skip records.
"""

from __future__ import annotations

from psycopg import Connection, sql

from config.settings import get_settings

from backend.db import get_connection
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
STATE_OUT_OF_COVERAGE = "out_of_coverage"
STATE_NO_DATA_FOR_DATE = "no_data_for_date"
STATE_NO_DATA_SOURCE = "no_data_source"
STATE_NO_FEATURES = "no_features"

_CLASS_FIELDS = ("class_code", "pixel_value", "class_name", "description", "color_hex", "source_name", "source_date")


def _classes_tbl():
    s = get_settings()
    return table_ident(s.db_schema, s.landcover_classes_table)


def list_classes() -> list[dict]:
    """Classification legend ordered by class_code ([] if the table is absent)."""
    s = get_settings()
    with get_connection() as conn:
        if not table_exists(conn, s.db_schema, s.landcover_classes_table):
            return []
        query = sql.SQL("SELECT {f} FROM {t} ORDER BY class_code").format(
            f=sql.SQL(", ").join(sql.Identifier(c) for c in _CLASS_FIELDS), t=_classes_tbl()
        )
        return conn.execute(query).fetchall()


def get_class_by_code(class_code: int) -> dict | None:
    s = get_settings()
    with get_connection() as conn:
        if not table_exists(conn, s.db_schema, s.landcover_classes_table):
            return None
        query = sql.SQL("SELECT {f} FROM {t} WHERE class_code = %s").format(
            f=sql.SQL(", ").join(sql.Identifier(c) for c in _CLASS_FIELDS), t=_classes_tbl()
        )
        return conn.execute(query, (class_code,)).fetchone()


def _empty_state(conn: Connection, tbl, rast_col: str, geom_cond, geom_params: list, flt: DateFilter | None) -> str:
    """Explain why a spatial lookup returned nothing (distinguishes the cases).

    Returns one of: no_data_source, out_of_coverage, no_data_for_date, or
    no_features (tiles exist for this place/date but nothing matched).
    """
    s = get_settings()
    if not table_has_rows(conn, s.db_schema, s.landcover_raster_table):
        return STATE_NO_DATA_SOURCE

    r = sql.Identifier(rast_col)
    base = sql.SQL(
        "SELECT EXISTS (SELECT 1 FROM {t} WHERE ST_ConvexHull({r}) && {g} AND ST_Intersects({r}, {g}){d}) AS e"
    )
    anywhere = conn.execute(base.format(t=tbl, r=r, g=geom_cond, d=sql.SQL("")), geom_params + geom_params).fetchone()["e"]
    if not anywhere:
        return STATE_OUT_OF_COVERAGE
    if flt is not None and flt.active:
        dclause, dparams = date_clause("source_date", flt)
        in_window = conn.execute(
            base.format(t=tbl, r=r, g=geom_cond, d=dclause), geom_params + geom_params + dparams
        ).fetchone()["e"]
        if not in_window:
            return STATE_NO_DATA_FOR_DATE
    return STATE_NO_FEATURES


def lookup_point(lat: float, lon: float, flt: DateFilter | None = None) -> dict:
    """Return ``{"state": ..., "pixel_value", "source_name", "source_date", ...}``."""
    validate_lat_lon(lat, lon)
    s = get_settings()
    tbl = table_ident(s.db_schema, s.landcover_raster_table)
    rast = sql.Identifier(s.raster_column)

    with get_connection() as conn:
        if not table_exists(conn, s.db_schema, s.landcover_raster_table):
            return {"state": STATE_NO_DATA_SOURCE}
        srid = get_raster_srid(conn, s.db_schema, s.landcover_raster_table, s.raster_column)
        pt = point_expr(srid)
        dclause, dparams = date_clause("source_date", flt)

        query = sql.SQL(
            "SELECT source_name, source_date, ST_Value({r}, 1, {pt}) AS pixel_value, "
            "ST_PixelWidth({r}) AS pixel_size_x, ST_PixelHeight({r}) AS pixel_size_y "
            "FROM {t} WHERE ST_ConvexHull({r}) && {pt} AND ST_Intersects({r}, {pt}){d} "
            "ORDER BY source_date DESC NULLS LAST, rid LIMIT 1"
        ).format(r=rast, pt=pt, t=tbl, d=dclause)
        row = conn.execute(query, [lon, lat, lon, lat, lon, lat, *dparams]).fetchone()

        if row is None:
            state = _empty_state(conn, tbl, s.raster_column, pt, [lon, lat], flt)
            return {"state": STATE_NODATA if state == STATE_NO_FEATURES else state}

        value = row["pixel_value"]
        return {
            "state": STATE_OK if value is not None else STATE_NODATA,
            "pixel_value": int(round(value)) if value is not None else None,
            "source_name": row["source_name"],
            "source_date": row["source_date"],
            "pixel_size_x": row["pixel_size_x"],
            "pixel_size_y": abs(row["pixel_size_y"]),
            "crs": f"EPSG:{srid}",
        }


def classes_by_pixel_value() -> dict[int, dict]:
    return {c["pixel_value"]: c for c in list_classes()}


def list_polygons(
    bbox: BBox,
    pixel_value: int | None,
    flt: DateFilter | None,
    limit: int,
    offset: int,
) -> dict:
    """Polygonize land cover inside ``bbox``.

    Returns ``{"state", "rows", "total"}``; each row has a GeoJSON geometry in
    EPSG:4326 (lon, lat), the pixel value, class info (if in the legend) and the
    tile's source/date.
    """
    s = get_settings()
    tbl = table_ident(s.db_schema, s.landcover_raster_table)
    classes = _classes_tbl()
    rast = sql.Identifier(s.raster_column)
    bbox_params = [bbox.min_lon, bbox.min_lat, bbox.max_lon, bbox.max_lat]

    with get_connection() as conn:
        if not table_exists(conn, s.db_schema, s.landcover_raster_table):
            return {"state": STATE_NO_DATA_SOURCE, "rows": [], "total": 0}
        srid = get_raster_srid(conn, s.db_schema, s.landcover_raster_table, s.raster_column)
        dclause, dparams = date_clause("source_date", flt)
        has_classes = table_exists(conn, s.db_schema, s.landcover_classes_table)

        out_geom = sql.SQL("p.geom") if srid == 4326 else sql.SQL("ST_Transform(p.geom, 4326)")
        class_join = (
            sql.SQL("LEFT JOIN {c} c ON c.pixel_value = p.val").format(c=classes)
            if has_classes
            else sql.SQL("")
        )
        class_cols = (
            sql.SQL("c.class_code, c.class_name, c.description, c.color_hex")
            if has_classes
            else sql.SQL("NULL::int AS class_code, NULL::text AS class_name, NULL::text AS description, NULL::text AS color_hex")
        )

        base = sql.SQL(
            "WITH bb AS (SELECT {bbox} AS g), "
            "tiles AS ( "
            "  SELECT t.rid, t.source_name, t.source_date, ST_Clip(t.{r}, 1, bb.g, true) AS rast "
            "  FROM {t} t, bb "
            "  WHERE ST_ConvexHull(t.{r}) && bb.g AND ST_Intersects(t.{r}, bb.g){d} "
            "), "
            "polys AS ( "
            "  SELECT tl.rid, tl.source_name, tl.source_date, p.geom, p.val::int AS val "
            "  FROM tiles tl CROSS JOIN LATERAL ST_DumpAsPolygons(tl.rast, 1, true) AS p "
            "  WHERE (%s::int IS NULL OR p.val::int = %s::int) AND NOT ST_IsEmpty(p.geom) "
            ") "
        ).format(bbox=bbox_expr(srid), r=rast, t=tbl, d=dclause)

        params: list = [*bbox_params, *dparams, pixel_value, pixel_value]

        page = sql.SQL(
            "SELECT p.rid, p.source_name, p.source_date, p.val AS pixel_value, {cc}, "
            "'lc-' || p.val || '-' || left(md5(ST_AsEWKB(p.geom)), 10) AS feature_id, "
            "ST_AsGeoJSON({og}, 7)::jsonb AS geometry, COUNT(*) OVER () AS total "
            "FROM polys p {cj} "
            "ORDER BY p.val, p.rid, ST_YMax(p.geom) DESC, ST_XMin(p.geom), md5(ST_AsBinary(p.geom)) "
            "LIMIT %s OFFSET %s"
        ).format(cc=class_cols, og=out_geom, cj=class_join)

        rows = conn.execute(base + page, [*params, limit, offset]).fetchall()

        if rows:
            total = int(rows[0]["total"])
        elif offset > 0:
            cnt = conn.execute(base + sql.SQL("SELECT COUNT(*) AS n FROM polys"), params).fetchone()
            total = int(cnt["n"])
        else:
            total = 0

        for r in rows:
            r.pop("total", None)

        if total > 0:
            return {"state": STATE_OK, "rows": rows, "total": total}

        # Nothing returned: explain why.
        bb_cond = bbox_expr(srid)
        state = _empty_state(conn, tbl, s.raster_column, bb_cond, bbox_params, flt)
        return {"state": state, "rows": [], "total": 0}
