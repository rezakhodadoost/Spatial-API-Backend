-- Only for a disposable benchmark database, never for production.
INSERT INTO layers (name, title, geometry_type)
VALUES ('benchmark_points', 'Synthetic benchmark', 'POINT');
INSERT INTO features (layer_id, properties, geom)
SELECT 1,
       jsonb_build_object('fclass', CASE WHEN i % 5 = 0 THEN 'park' ELSE 'other' END),
       ST_SetSRID(ST_MakePoint(51.05 + (i % 250) * 0.002, 35.5 + (i / 250) * 0.002), 4326)
FROM generate_series(0, 24999) AS i;
ANALYZE features;
ANALYZE layers;
