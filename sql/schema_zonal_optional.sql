-- OPTIONAL tables. Create them ONLY when real NDVI/LST zonal statistics exist
-- (e.g. produced from Sentinel-2 / Sentinel-3 rasters per neighborhood).
-- Without these tables GET /context returns ndvi = null and lst = null.

CREATE TABLE IF NOT EXISTS ndvi_zonal_stats (
    area_id          integer NOT NULL,
    observation_date date    NOT NULL,
    mean_value       double precision,
    min_value        double precision,
    max_value        double precision,
    pixel_count      integer,
    source_name      text    NOT NULL,
    PRIMARY KEY (area_id, observation_date)
);

CREATE TABLE IF NOT EXISTS lst_zonal_stats (
    area_id          integer NOT NULL,
    observation_date date    NOT NULL,
    mean_value       double precision,
    min_value        double precision,
    max_value        double precision,
    pixel_count      integer,
    temperature_unit text    NOT NULL DEFAULT 'C',
    source_name      text    NOT NULL,
    PRIMARY KEY (area_id, observation_date)
);
