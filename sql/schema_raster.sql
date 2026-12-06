-- Raster tables for Task 4 (land cover, NDVI, LST). Requires postgis_raster.
-- Rasters are stored as tiles (one row per tile) and must use ONE CRS per table.
-- Every band MUST have a NoData value defined (clouds / outside-data pixels).
-- If the real database already has raster tables, do NOT run this file; run
-- scripts/inspect_db.py and adapt the table names in .env instead.

CREATE EXTENSION IF NOT EXISTS postgis_raster;

-- Classification legend (not pixel data). Seed it from the legend of the
-- product that was really loaded; see landcover_classes_esa_worldcover.sql.
CREATE TABLE IF NOT EXISTS landcover_classes (
    class_code   integer PRIMARY KEY,
    pixel_value  integer NOT NULL UNIQUE,   -- value stored in the raster
    class_name   text    NOT NULL,
    description  text,
    color_hex    text,
    source_name  text    NOT NULL,
    source_date  date
);

CREATE TABLE IF NOT EXISTS landcover_raster (
    rid            serial PRIMARY KEY,
    rast           raster NOT NULL,         -- band 1 = class pixel value
    source_name    text   NOT NULL,
    source_date    date,                    -- product date / reference period
    product_version text
);
CREATE INDEX IF NOT EXISTS landcover_raster_hull_gix
    ON landcover_raster USING GIST (ST_ConvexHull(rast));

-- NDVI tiles. Pixel = NDVI (or scaled NDVI: physical = pixel*scale_factor + add_offset).
CREATE TABLE IF NOT EXISTS ndvi_raster (
    rid              serial PRIMARY KEY,
    rast             raster NOT NULL,       -- band 1 = NDVI
    observation_date date   NOT NULL,
    source_name      text   NOT NULL,
    scale_factor     double precision NOT NULL DEFAULT 1 CHECK (scale_factor > 0),
    add_offset       double precision NOT NULL DEFAULT 0,
    cloud_cover_pct  double precision
);
CREATE INDEX IF NOT EXISTS ndvi_raster_hull_gix ON ndvi_raster USING GIST (ST_ConvexHull(rast));
CREATE INDEX IF NOT EXISTS ndvi_raster_date_idx ON ndvi_raster (observation_date);

-- LST tiles. physical = pixel*scale_factor + add_offset, in value_unit (K or C).
-- The API always reports degrees Celsius (K is converted by subtracting 273.15).
CREATE TABLE IF NOT EXISTS lst_raster (
    rid              serial PRIMARY KEY,
    rast             raster NOT NULL,       -- band 1 = LST
    observation_date date   NOT NULL,
    source_name      text   NOT NULL,
    value_unit       text   NOT NULL CHECK (value_unit IN ('K', 'C')),
    scale_factor     double precision NOT NULL DEFAULT 1 CHECK (scale_factor > 0),
    add_offset       double precision NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS lst_raster_hull_gix ON lst_raster USING GIST (ST_ConvexHull(rast));
CREATE INDEX IF NOT EXISTS lst_raster_date_idx ON lst_raster (observation_date);
