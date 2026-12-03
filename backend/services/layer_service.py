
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

async def create_layer_in_db(body) -> dict:
    """
    Create a new spatial layer in PostGIS.
    """

    if db_pool.pool is None:
        raise RuntimeError("Database connection is not available")

    geometry_mapping = {
        "Point": "POINT",
        "LineString": "LINESTRING",
        "Polygon": "POLYGON",
        "Mixed": "GEOMETRY",
    }

    geometry_type = geometry_mapping.get(body.geometry_type)

    if geometry_type is None:
        raise ValueError("Invalid geometry type")

    query = """
        INSERT INTO layers (
            name,
            title,
            description,
            geometry_type,
            srid
        )
        VALUES (%s, %s, %s, %s, %s)

        RETURNING
            id::text AS id,
            name,
            description,

            CASE
                WHEN geometry_type = 'POINT' THEN 'Point'
                WHEN geometry_type = 'LINESTRING' THEN 'LineString'
                WHEN geometry_type = 'POLYGON' THEN 'Polygon'
                ELSE 'Mixed'
            END AS geometry_type,

            srid,
            created_at::text AS created_at;
    """

    async with db_pool.pool.connection() as connection:
        async with connection.cursor(row_factory=dict_row) as cursor:
            await cursor.execute(
                query,
                (
                    body.name,
                    body.name,
                    body.description,
                    geometry_type,
                    body.srid,
                ),
            )

            row = await cursor.fetchone()

    result = dict(row)
    result["feature_count"] = 0
    result["bbox"] = None

    return result
