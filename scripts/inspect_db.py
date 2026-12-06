"""Inspect the REAL database and print a data-availability report (Markdown).

Read-only. Checks, for neighborhoods / services / landcover / NDVI / LST tables:
existence, row count, geometry type, SRID, spatial (GiST) index, empty or
invalid geometries and NULL counts of the columns the API needs.

Usage:
    python -m scripts.inspect_db > inspect_report.md

Connection settings come from .env (DATABASE_URL or DB_*). No credentials are
printed. Paste the output into docs/db/Database_Spatial_Report.md.
"""

from __future__ import annotations

import sys

import psycopg
from psycopg import sql
from psycopg.rows import dict_row

from config.settings import ConfigError, get_settings

REQUIRED_COLUMNS = {
    "neighborhoods": ["area_id", "name", "area_code", "area_size", "area_unit", "source_name"],
    "services": ["service_id", "name", "service_type", "category", "address", "area_id", "source_name"],
    "landcover": ["land_cover_id", "class_code", "class_name", "source_name", "source_date"],
}


def q(conn, text, params=()):
    return conn.execute(text, params).fetchall()


def inspect_table(conn, schema: str, table: str, geom_col: str, required: list[str] | None) -> list[str]:
    out = [f"### `{schema}.{table}`"]
    exists = conn.execute("SELECT to_regclass(%s) IS NOT NULL AS p", (f'"{schema}"."{table}"',)).fetchone()["p"]
    if not exists:
        out.append("- **MISSING**: table does not exist.\n")
        return out

    tbl = sql.SQL("{}.{}").format(sql.Identifier(schema), sql.Identifier(table))
    n = conn.execute(sql.SQL("SELECT COUNT(*) AS n FROM {}").format(tbl)).fetchone()["n"]
    out.append(f"- rows: {n}")

    cols = {r["column_name"]: r["data_type"] for r in q(
        conn,
        "SELECT column_name, data_type FROM information_schema.columns "
        "WHERE table_schema = %s AND table_name = %s ORDER BY ordinal_position",
        (schema, table),
    )}
    out.append(f"- columns: {', '.join(f'{c} ({t})' for c, t in cols.items())}")
    if required:
        missing = [c for c in required if c not in cols]
        out.append(f"- missing expected columns: {', '.join(missing) if missing else 'none'}")

    gc = conn.execute(
        "SELECT type, srid FROM geometry_columns "
        "WHERE f_table_schema = %s AND f_table_name = %s AND f_geometry_column = %s",
        (schema, table, geom_col),
    ).fetchone()
    if gc is None:
        out.append(f"- geometry column `{geom_col}`: **not registered in geometry_columns** (check name/type)")
    else:
        out.append(f"- geometry: type={gc['type']}, declared SRID={gc['srid']}"
                   + ("  **(SRID 0 = unknown!)**" if gc["srid"] == 0 else ""))
        idx = conn.execute(
            "SELECT COUNT(*) AS n FROM pg_indexes WHERE schemaname = %s AND tablename = %s "
            "AND indexdef ILIKE '%%gist%%'", (schema, table)
        ).fetchone()["n"]
        out.append(f"- GiST spatial index: {'yes' if idx else '**NO (queries will be slow)**'}")
        if n:
            g = sql.Identifier(geom_col)
            stats = conn.execute(sql.SQL(
                "SELECT COUNT(*) FILTER (WHERE {g} IS NULL) AS null_geom, "
                "COUNT(*) FILTER (WHERE {g} IS NOT NULL AND ST_IsEmpty({g})) AS empty_geom, "
                "COUNT(*) FILTER (WHERE {g} IS NOT NULL AND NOT ST_IsValid({g})) AS invalid_geom, "
                "ST_AsText(ST_Extent({g})) AS extent FROM {t}").format(g=g, t=tbl)).fetchone()
            out.append(f"- NULL geometries: {stats['null_geom']}, empty: {stats['empty_geom']}, invalid: {stats['invalid_geom']}")
            out.append(f"- extent (layer SRID): {stats['extent']}")
    if required and n:
        for c in required:
            if c in cols:
                nulls = conn.execute(sql.SQL("SELECT COUNT(*) AS n FROM {} WHERE {} IS NULL").format(tbl, sql.Identifier(c))).fetchone()["n"]
                if nulls:
                    out.append(f"- NULLs in `{c}`: {nulls}")
    out.append("")
    return out


def inspect_raster(conn, schema: str, table: str, col: str, label: str) -> list[str]:
    """Raster layer checks: existence, rows, CRS uniformity, NoData defined, pixel size, extent."""
    out = [f"### `{schema}.{table}` ({label}, raster)"]
    exists = conn.execute("SELECT to_regclass(%s) IS NOT NULL AS p", (f'"{schema}"."{table}"',)).fetchone()["p"]
    if not exists:
        out.append("- **MISSING**: table does not exist (the API reports status `no_data_source`).\n")
        return out
    tbl = sql.SQL("{}.{}").format(sql.Identifier(schema), sql.Identifier(table))
    c = sql.Identifier(col)
    r = conn.execute(sql.SQL(
        "SELECT COUNT(*) AS n, COUNT(DISTINCT ST_SRID({c})) AS srids, MIN(ST_SRID({c})) AS srid, "
        "COUNT(*) FILTER (WHERE ST_BandNoDataValue({c}, 1) IS NULL) AS no_nodata, "
        "MIN(ST_PixelWidth({c})) AS px_min, MAX(ST_PixelWidth({c})) AS px_max, "
        "COUNT(DISTINCT ST_BandPixelType({c}, 1)) AS ptypes, "
        "ST_AsText(ST_Extent(ST_ConvexHull({c}))) AS extent FROM {t}").format(c=c, t=tbl)).fetchone()
    out.append(f"- tiles: {r['n']}")
    if r["n"]:
        out.append(f"- CRS: EPSG:{r['srid']}" + ("  **(MIXED CRS in one table: not supported)**" if r["srids"] > 1 else ""))
        out.append(f"- pixel size (CRS units): {r['px_min']} .. {r['px_max']}")
        out.append(f"- distinct pixel types: {r['ptypes']}")
        out.append(f"- tiles whose band 1 has NO NoData value: {r['no_nodata']}" + ("  **(define NoData, the API relies on it)**" if r["no_nodata"] else ""))
        out.append(f"- extent (raster CRS): {r['extent']}")
        cols = {x["column_name"] for x in q(conn, "SELECT column_name FROM information_schema.columns WHERE table_schema=%s AND table_name=%s", (schema, table))}
        for dc in ("observation_date", "source_date"):
            if dc in cols:
                d = conn.execute(sql.SQL("SELECT MIN({d}) AS a, MAX({d}) AS b, COUNT(DISTINCT {d}) AS n FROM {t}").format(d=sql.Identifier(dc), t=tbl)).fetchone()
                out.append(f"- `{dc}`: {d['a']} .. {d['b']} ({d['n']} distinct)")
    out.append("")
    return out


def main() -> int:
    try:
        s = get_settings()
        conninfo = s.conninfo()
    except ConfigError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 2

    try:
        with psycopg.connect(conninfo, row_factory=dict_row, connect_timeout=s.connect_timeout) as conn:
            conn.read_only = True
            print("# Database inspection report (auto-generated, read-only)\n")
            pg = conn.execute("SELECT PostGIS_Lib_Version() AS v").fetchone()["v"]
            print(f"- PostGIS version: {pg}\n")
            plan = [
                (s.neighborhoods_table, REQUIRED_COLUMNS["neighborhoods"]),
                (s.services_table, REQUIRED_COLUMNS["services"]),
                (s.landcover_table, REQUIRED_COLUMNS["landcover"]),
            ]
            for table, required in plan:
                print("\n".join(inspect_table(conn, s.db_schema, table, s.geom_column, required)))
            for label, table in (("NDVI", s.ndvi_table), ("LST", s.lst_table)):
                print(f"## {label} (optional)")
                print("\n".join(inspect_table(conn, s.db_schema, table, s.geom_column, None)))
            print("## Raster layers (Task 4)")
            for label, table in (("land cover", s.landcover_raster_table), ("NDVI", s.ndvi_raster_table), ("LST", s.lst_raster_table)):
                print("\n".join(inspect_raster(conn, s.db_schema, table, s.raster_column, label)))
    except psycopg.Error as exc:
        # Do not print the driver message: it may contain host/user details.
        print(f"Database error ({type(exc).__name__}). Check connection settings.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
