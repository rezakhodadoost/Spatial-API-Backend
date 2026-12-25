-- Apply after 001. For busy deployments schedule a maintenance window
-- or create these indexes CONCURRENTLY outside a transaction.
CREATE INDEX IF NOT EXISTS idx_features_geography
    ON features USING GIST ((geom::geography));
CREATE INDEX IF NOT EXISTS idx_features_layer_category
    ON features (layer_id, (properties ->> 'category'));
CREATE INDEX IF NOT EXISTS idx_features_layer_fclass
    ON features (layer_id, (properties ->> 'fclass'));
CREATE INDEX IF NOT EXISTS idx_features_layer_order
    ON features (layer_id, id);
CREATE INDEX IF NOT EXISTS idx_layers_source_date
    ON layers (source_date);
ANALYZE features;
ANALYZE layers;
