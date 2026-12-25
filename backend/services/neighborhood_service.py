
import json

from psycopg.rows import dict_row

from backend.db import pool as db_pool


NEIGHBORHOOD_LAYER_NAME = "tehran_neighborhoods"


def _feature_from_row(row):
    geometry = row["geometry"]

    if isinstance(geometry, str):
        geometry = json.loads(geometry)

    return {
        "type": "Feature",
        "id": str(row["id"]),
        "geometry": geometry,
        "properties": row["properties"] or {},
    }


def _validate_bbox(bbox):
    if bbox is None:
        return None

    try:
        values = [float(value.strip()) for value in bbox.split(",")]
    except ValueError:
        raise ValueError("Invalid bbox format")

    if len(values) != 4:
        raise ValueError("Invalid bbox format")

    min_lon, min_lat, max_lon, max_lat = values

    if not (
        -180 <= min_lon <= 180
        and -180 <= max_lon <= 180
        and -90 <= min_lat <= 90
        and -90 <= max_lat <= 90
        and min_lon <= max_lon
        and min_lat <= max_lat
    ):
        raise ValueError("Invalid bbox coordinates")

    return values


async def _get_neighborhood_layer(connection):
    async with connection.cursor() as cursor:
        await cursor.execute(
            """
            SELECT id
            FROM layers
            WHERE name = %s
              AND geometry_type = 'POLYGON'
            """,
            (NEIGHBORHOOD_LAYER_NAME,),
        )

        row = await cursor.fetchone()

    return row[0] if row else None


async def list_neighborhoods(
    bbox: str | None = None,
    limit: int = 100,
    offset: int = 0,
):
    bbox_values = _validate_bbox(bbox)

    if db_pool.pool is None:
        raise RuntimeError("Database connection is not available")


    async with db_pool.pool.connection() as connection:
        layer_id = await _get_neighborhood_layer(connection)

        if layer_id is None:
            return None

        conditions = ["layer_id = %s"]
        params = [layer_id]

        if bbox_values is not None:
            conditions.append(
                """
                ST_Intersects(
                    geom,
                    ST_MakeEnvelope(%s, %s, %s, %s, 4326)
                )
                """
            )
            params.extend(bbox_values)

        where_clause = " AND ".join(conditions)

        # Get total number of matching neighborhoods
        async with connection.cursor() as cursor:
            await cursor.execute(
                f"""
                SELECT COUNT(*)
                FROM features
                WHERE {where_clause}
                """,
                tuple(params),
            )

            total = (await cursor.fetchone())[0]

        # Get paginated neighborhoods
        async with connection.cursor(row_factory=dict_row) as cursor:
            await cursor.execute(
                f"""
                SELECT
                    features.id::text AS id,
                    ST_AsGeoJSON(features.geom) AS geometry,
                    features.properties
                FROM features
                WHERE {where_clause}
                ORDER BY features.id
                LIMIT %s OFFSET %s
                """,
                tuple(params + [limit, offset]),
            )

            rows = await cursor.fetchall()

    features = [_feature_from_row(row) for row in rows]

    return {
        "data": {
            "type": "FeatureCollection",
            "features": features,
        },
        "meta": {
            "count": len(features),
            "total": total,
            "limit": limit,
            "offset": offset,
        },
    }

async def get_neighborhood(neighborhood_id: int):
    if db_pool.pool is None:
        raise RuntimeError("Database connection is not available")

    async with db_pool.pool.connection() as connection:
        layer_id = await _get_neighborhood_layer(connection)

        if layer_id is None:
            return None

        async with connection.cursor(row_factory=dict_row) as cursor:
            await cursor.execute(
                """
                SELECT
                    id::text AS id,
                    ST_AsGeoJSON(geom) AS geometry,
                    properties
                FROM features
                WHERE layer_id = %s
                  AND id = %s
                """,
                (layer_id, neighborhood_id),
            )

            row = await cursor.fetchone()

    return _feature_from_row(row) if row else None
