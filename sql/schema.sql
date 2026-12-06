-- Reference schema expected by the repository layer (PostgreSQL + PostGIS).
-- Column names follow docs/data/Data_Schema_Report.md.
-- If the REAL database already has these tables, DO NOT run this file; use
-- scripts/inspect_db.py to compare the real structure with these expectations.

CREATE EXTENSION IF NOT EXISTS postgis;

CREATE TABLE IF NOT EXISTS neighborhoods (
    area_id      integer PRIMARY KEY,
    name         text    NOT NULL,
    area_code    text,
    area_size    double precision,
    area_unit    text,
    source_name  text    NOT NULL,
    geom         geometry(MultiPolygon, 4326) NOT NULL
);
CREATE INDEX IF NOT EXISTS neighborhoods_geom_gix ON neighborhoods USING GIST (geom);

CREATE TABLE IF NOT EXISTS services (
    service_id   integer PRIMARY KEY,
    name         text    NOT NULL,
    service_type text    NOT NULL,
    category     text,
    address      text,
    area_id      integer,
    source_name  text    NOT NULL,
    geom         geometry(Point, 4326) NOT NULL
);
CREATE INDEX IF NOT EXISTS services_geom_gix ON services USING GIST (geom);
CREATE INDEX IF NOT EXISTS services_type_idx ON services (service_type);

CREATE TABLE IF NOT EXISTS landcover (
    land_cover_id integer PRIMARY KEY,
    class_code    integer NOT NULL,
    class_name    text    NOT NULL,
    source_name   text    NOT NULL,
    source_date   date,
    geom          geometry(MultiPolygon, 4326) NOT NULL
);
CREATE INDEX IF NOT EXISTS landcover_geom_gix ON landcover USING GIST (geom);
