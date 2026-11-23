
from datetime import datetime, timezone

from backend.services.mock_data import LAYER


def list_layers(
    limit: int = 20,
    offset: int = 0,
    geometry_type: str | None = None,
):
    items = [
        LAYER
    ] if offset == 0 and (
        geometry_type is None
        or geometry_type == LAYER["geometry_type"]
    ) else []

    return {
        "data": items,
        "meta": {
            "count": len(items),
            "total": 1,
            "limit": limit,
            "offset": offset,
        },
    }


def get_layer(layer_id: str):
    if layer_id != LAYER["id"]:
        return None

    return {
        **LAYER,
        "bbox": [51.3, 35.6, 51.5, 35.8],
    }


def create_layer(body):
    return {
        "id": "l_mock",
        "name": body.name,
        "description": body.description,
        "geometry_type": body.geometry_type,
        "srid": 4326,
        "feature_count": 0,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }


def delete_layer(layer_id: str):
    if layer_id != LAYER["id"]:
        return None

    return {
        "id": layer_id,
        "deleted": True,
        "deleted_features": LAYER["feature_count"],
    }
