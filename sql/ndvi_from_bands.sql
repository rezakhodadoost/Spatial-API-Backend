-- Recipe: build an NDVI raster table from Sentinel-2 L2A band rasters inside PostGIS.
-- Run it manually after loading the two band rasters (e.g. with raster2pgsql -t 256x256).
-- Nothing here is executed by the application.
--
-- Method
--   NDVI = (NIR - Red) / (NIR + Red)      Sentinel-2: NIR = B08 (842 nm), Red = B04 (665 nm), both 10 m.
--   Reflectance = (DN + BOA_ADD_OFFSET) / 10000.
--   For L2A products with processing baseline >= 04.00 (since 25 Jan 2022) BOA_ADD_OFFSET = -1000,
--   and it MUST be applied before the ratio; skipping it biases NDVI. Check the product metadata.
--   Mask clouds/shadows/snow with the Scene Classification Layer (SCL) before loading, or store them as NoData.
--   NoData in either band is written as -9999 and the output band NoData is set to -9999
--   (never 0, which is a legitimate NDVI value).
--   Result is a 32-bit float raster in [-1, 1]; non-finite results (NIR + Red = 0) become NoData.
--
-- Assumptions: tables s2_b04 / s2_b08 hold co-registered, identically tiled rasters (same rid grid),
-- band 1 = DN (16-bit unsigned) with NoData = 0, EPSG preserved from the source (UTM).

INSERT INTO ndvi_raster (rast, observation_date, source_name, scale_factor, add_offset, cloud_cover_pct)
SELECT ST_SetBandNoDataValue(
         ST_MapAlgebra(
           nir.rast, 1,
           red.rast, 1,
           '(([rast1.val] - 1000.0) - ([rast2.val] - 1000.0)) / NULLIF(([rast1.val] - 1000.0) + ([rast2.val] - 1000.0), 0)'::text,
           '32BF'::text, 'INTERSECTION'::text, '-9999'::text, '-9999'::text, -9999::double precision),
         1, -9999),
       DATE '2025-06-01',                       -- acquisition date from the product metadata
       'Sentinel-2 L2A (B08, B04)',             -- source description
       1, 0,
       NULL                                     -- scene cloud cover %, if known
FROM s2_b08 nir
JOIN s2_b04 red ON red.rid = nir.rid;
-- (The 10000 reflectance scale cancels in the ratio; the -1000 offset does not.)
