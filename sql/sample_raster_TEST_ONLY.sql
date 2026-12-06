-- SYNTHETIC RASTER TEST FIXTURES. Never load into the real database and never
-- present as real data. Every row is tagged TEST_FIXTURE.
--
-- All rasters: 10 x 10 pixels of 0.01 deg, EPSG:4326, upper-left corner at
-- lon 51.30 / lat 35.70 (extent lon 51.30..51.40, lat 35.60..35.70).
-- pixel x = column (1..10, west->east), y = row (1..10, north->south).
--
-- Land cover: x<=5 -> 50 (Built-up), x>5 -> 10 (Tree cover); pixel (10,10) NoData.
-- NDVI 2025-06-01: x*0.08 ; pixel (1,1)=1.5 (invalid, out of [-1,1]) ; (2,1) NoData.
-- NDVI 2025-07-01: x*0.05.
-- LST 2025-06-01 (Kelvin, scale 0.02): raw = 14500 + x*100 -> 290+2x K ; (1,1) raw 100 (invalid) ; (2,1) NoData.
-- LST 2025-08-01 (Celsius, scale 1): 20 + x.

INSERT INTO landcover_classes (class_code, pixel_value, class_name, description, color_hex, source_name, source_date) VALUES
 (10, 10, 'Tree cover', 'Test legend entry', '#006400', 'TEST_FIXTURE', NULL),
 (50, 50, 'Built-up',   'Test legend entry', '#FA0000', 'TEST_FIXTURE', NULL);

INSERT INTO landcover_raster (rast, source_name, source_date)
SELECT ST_MapAlgebra(
         ST_AddBand(ST_MakeEmptyRaster(10, 10, 51.30, 35.70, 0.01, -0.01, 0, 0, 4326), 1, '8BUI', 1, 0),
         1, '8BUI',
         'CASE WHEN [rast.x] = 10 AND [rast.y] = 10 THEN NULL WHEN [rast.x] <= 5 THEN 50 ELSE 10 END',
         0),
       'TEST_FIXTURE', DATE '2021-01-01';

INSERT INTO ndvi_raster (rast, observation_date, source_name, scale_factor, add_offset)
SELECT ST_MapAlgebra(
         ST_AddBand(ST_MakeEmptyRaster(10, 10, 51.30, 35.70, 0.01, -0.01, 0, 0, 4326), 1, '32BF', 1, -9999),
         1, '32BF',
         e.expr, -9999),
       e.d, 'TEST_FIXTURE', 1, 0
FROM (VALUES
  (DATE '2025-06-01', 'CASE WHEN [rast.x] = 1 AND [rast.y] = 1 THEN 1.5 WHEN [rast.x] = 2 AND [rast.y] = 1 THEN NULL ELSE [rast.x] * 0.08 END'),
  (DATE '2025-07-01', '[rast.x] * 0.05')
) AS e(d, expr);

INSERT INTO lst_raster (rast, observation_date, source_name, value_unit, scale_factor, add_offset)
SELECT ST_MapAlgebra(
         ST_AddBand(ST_MakeEmptyRaster(10, 10, 51.30, 35.70, 0.01, -0.01, 0, 0, 4326), 1, e.ptype, 1, e.nodata),
         1, e.ptype, e.expr, e.nodata),
       e.d, 'TEST_FIXTURE', e.unit, e.scale, 0
FROM (VALUES
  (DATE '2025-06-01', '16BUI', 0::float8,
   'CASE WHEN [rast.x] = 1 AND [rast.y] = 1 THEN 100 WHEN [rast.x] = 2 AND [rast.y] = 1 THEN NULL ELSE 14500 + [rast.x] * 100 END', 'K', 0.02::float8),
  (DATE '2025-08-01', '32BF', -9999::float8, '20 + [rast.x]', 'C', 1::float8)
) AS e(d, ptype, nodata, expr, unit, scale);
