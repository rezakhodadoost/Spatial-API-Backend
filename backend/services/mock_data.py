
LAYER = {
    "id": "l_01",
    "name": "Hospitals",
    "description": "نمونه",
    "geometry_type": "Point",
    "srid": 4326,
    "feature_count": 1,
    "created_at": "2025-01-01T10:00:00Z",
}

FEATURE = {
    "type": "Feature",
    "id": "f_1001",
    "geometry": {
        "type": "Point",
        "coordinates": [51.389, 35.6892],
    },
    "properties": {
        "layer_id": "l_01",
        "name": "نمونه",
        "category": "hospital",
        "created_at": "2025-01-01T10:00:00Z",
        "updated_at": "2025-01-01T10:00:00Z",
    },
}

FC = {
    "type": "FeatureCollection",
    "features": [FEATURE],
}
