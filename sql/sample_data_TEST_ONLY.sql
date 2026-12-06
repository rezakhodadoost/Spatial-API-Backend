-- SYNTHETIC TEST FIXTURES. Never load into the production/real database and
-- never present these rows as real data. Every row is tagged TEST_FIXTURE.
--
-- Layout (lon/lat, EPSG:4326), two neighborhoods touching along lon = 51.40:
--   N1 [51.30..51.40] x [35.60..35.70]   N2 [51.40..51.50] x [35.60..35.70]
-- Land cover: class 50 (built-up) over lon 51.30..51.45, class 10 (tree cover)
-- over lon 51.45..51.50, both lat 35.60..35.70.

INSERT INTO neighborhoods (area_id, name, area_code, area_size, area_unit, source_name, geom) VALUES
 (1, 'Test Neighborhood A', 'TA', NULL, NULL, 'TEST_FIXTURE',
  ST_Multi(ST_MakeEnvelope(51.30, 35.60, 51.40, 35.70, 4326))),
 (2, 'Test Neighborhood B', 'TB', NULL, NULL, 'TEST_FIXTURE',
  ST_Multi(ST_MakeEnvelope(51.40, 35.60, 51.50, 35.70, 4326)));

INSERT INTO services (service_id, name, service_type, category, address, area_id, source_name, geom) VALUES
 (1, 'Test Hospital', 'hospital', 'health',    NULL, 1, 'TEST_FIXTURE', ST_SetSRID(ST_MakePoint(51.35, 35.65), 4326)),
 (2, 'Test School',   'school',   'education', NULL, 2, 'TEST_FIXTURE', ST_SetSRID(ST_MakePoint(51.45, 35.65), 4326)),
 (3, 'Test Park',     'park',     'leisure',   NULL, 2, 'TEST_FIXTURE', ST_SetSRID(ST_MakePoint(51.47, 35.62), 4326));

INSERT INTO landcover (land_cover_id, class_code, class_name, source_name, source_date, geom) VALUES
 (1, 50, 'Built-up',   'TEST_FIXTURE', NULL, ST_Multi(ST_MakeEnvelope(51.30, 35.60, 51.45, 35.70, 4326))),
 (2, 10, 'Tree cover', 'TEST_FIXTURE', NULL, ST_Multi(ST_MakeEnvelope(51.45, 35.60, 51.50, 35.70, 4326)));
