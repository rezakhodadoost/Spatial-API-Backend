
-- 1. Spatial layers
CREATE TABLE IF NOT EXISTS layers (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE,
    title VARCHAR(200) NOT NULL,
    description TEXT,
    geometry_type VARCHAR(30) NOT NULL,
    source VARCHAR(255),
    source_date DATE,
    srid INTEGER NOT NULL DEFAULT 4326,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT valid_geometry_type
    CHECK (
        geometry_type IN (
            'POINT',
            'LINESTRING',
            'POLYGON',
            'MULTIPOINT',
            'MULTILINESTRING',
            'MULTIPOLYGON',
            'GEOMETRY'
        )
    )
);


-- 2. Spatial features
CREATE TABLE IF NOT EXISTS features (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    layer_id BIGINT NOT NULL
        REFERENCES layers(id) ON DELETE CASCADE,

    properties JSONB NOT NULL DEFAULT '{}'::jsonb,

    geom GEOMETRY(GEOMETRY, 4326) NOT NULL,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);


-- 3. Indexes
CREATE INDEX IF NOT EXISTS idx_features_layer_id
ON features(layer_id);

CREATE INDEX IF NOT EXISTS idx_features_geom
ON features USING GIST(geom);

CREATE INDEX IF NOT EXISTS idx_features_properties
ON features USING GIN(properties);
