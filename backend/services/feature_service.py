import json
import math
from datetime import date

from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from backend.db import pool as db_pool


def _geometry_dict(geometry):
    if hasattr(geometry, "model_dump"):
        return geometry.model_dump()
    return geometry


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


async def _layer_exists(connection, layer_id):
    async with connection.cursor() as cursor:
        await cursor.execute(
            "SELECT 1 FROM layers WHERE id = %s",
            (layer_id,),
        )
        return await cursor.fetchone() is not None


async def _get_feature(connection, layer_id, feature_id):
    async with connection.cursor(row_factory=dict_row) as cursor:
        await cursor.execute(
            """
            SELECT
                id::text AS id,
                ST_AsGeoJSON(geom) AS geometry,
                properties
            FROM features
            WHERE layer_id = %s AND id = %s
            """,
            (layer_id, feature_id),
        )
        row = await cursor.fetchone()

    return _feature_from_row(row) if row else None


async def list_features(
    layer_id: str,
    bbox: str | None = None,
    category: str | None = None,
    class_filter: str | None = None,
    source_date: date | None = None,
    limit: int = 100,
    offset: int = 0,
    simplify_tolerance: float = 0,
):
    bbox_values = None

    if bbox is not None:
        try:
            bbox_values = [float(value.strip()) for value in bbox.split(",")]
        except ValueError:
            raise ValueError("Invalid bbox format")

        if len(bbox_values) != 4:
            raise ValueError("Invalid bbox format")

        if not all(math.isfinite(value) for value in bbox_values):
            raise ValueError("Invalid bbox coordinates")

        min_lng, min_lat, max_lng, max_lat = bbox_values

        if not (
            -180 <= min_lng <= 180
            and -180 <= max_lng <= 180
            and -90 <= min_lat <= 90
            and -90 <= max_lat <= 90
            and min_lng <= max_lng
            and min_lat <= max_lat
        ):
            raise ValueError("Invalid bbox coordinates")

    if db_pool.pool is None:
        raise RuntimeError("Database connection is not available")

    async with db_pool.pool.connection() as connection:
        if not await _layer_exists(connection, layer_id):
            return None

        conditions = ["layer_id = %s"]
        params = [layer_id]

        if category is not None:
            conditions.append("properties ->> 'category' = %s")
            params.append(category)

        if class_filter is not None:
            conditions.append("properties ->> 'fclass' = %s")
            params.append(class_filter)

        if source_date is not None:
            conditions.append(
                "EXISTS (SELECT 1 FROM layers l "
                "WHERE l.id = features.layer_id AND l.source_date = %s)"
            )
            params.append(source_date)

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

        async with connection.cursor() as cursor:
            await cursor.execute(
                f"SELECT COUNT(*) FROM features WHERE {where_clause}",
                tuple(params),
            )
            total = (await cursor.fetchone())[0]

        # Simplification changes only the returned geometry, never filtering/counting.
        geometry_expression = "geom"
        geometry_params = []
        if not math.isfinite(simplify_tolerance) or not 0 <= simplify_tolerance <= 0.01:
            raise ValueError("Invalid simplification tolerance")
        if simplify_tolerance:
            geometry_expression = "ST_SimplifyPreserveTopology(geom, %s)"
            geometry_params = [simplify_tolerance]
        query = f"""
            SELECT
                id::text AS id,
                ST_AsGeoJSON({geometry_expression}) AS geometry,
                properties
            FROM features
            WHERE {where_clause}
            ORDER BY id
            LIMIT %s OFFSET %s
        """

        async with connection.cursor(row_factory=dict_row) as cursor:
            await cursor.execute(
                query,
                tuple(geometry_params + params + [limit, offset]),
            )
            rows = await cursor.fetchall()

    items = [_feature_from_row(row) for row in rows]

    return {
        "data": {
            "type": "FeatureCollection",
            "features": items,
        },
        "meta": {
            "count": len(items),
            "total": total,
            "limit": limit,
            "offset": offset,
        },
    }


async def get_feature(layer_id: str, feature_id: str):
    if db_pool.pool is None:
        raise RuntimeError("Database connection is not available")

    async with db_pool.pool.connection() as connection:
        return await _get_feature(connection, layer_id, feature_id)


async def create_feature(layer_id: str, body):
    if db_pool.pool is None:
        raise RuntimeError("Database connection is not available")

    geometry = _geometry_dict(body.geometry)
    properties = body.properties or {}

    async with db_pool.pool.connection() as connection:
        if not await _layer_exists(connection, layer_id):
            return None

        async with connection.cursor() as cursor:
            await cursor.execute(
                """
                SELECT geometry_type
                FROM layers
                WHERE id = %s
                """,
                (layer_id,),
            )
            layer = await cursor.fetchone()

            allowed_types = {
                "POINT": ["Point"],
                "LINESTRING": ["LineString"],
                "POLYGON": ["Polygon"],
                "GEOMETRY": [
                    "Point", "LineString", "Polygon",
                    "MultiPoint", "MultiLineString", "MultiPolygon",
                ],
            }

            if geometry["type"] not in allowed_types.get(layer[0], []):
                raise ValueError(
                    "Feature geometry type does not match layer geometry type"
                )

            await cursor.execute(
                """
                INSERT INTO features (layer_id, properties, geom)
                VALUES (
                    %s,
                    %s,
                    ST_SetSRID(
                        ST_GeomFromGeoJSON(%s),
                        4326
                    )
                )
                RETURNING id::text AS id
                """,
                (
                    layer_id,
                    Jsonb(properties),
                    json.dumps(geometry),
                ),
            )

            row = await cursor.fetchone()

        return await _get_feature(connection, layer_id, row[0])


async def update_feature(layer_id: str, feature_id: str, body):
    if db_pool.pool is None:
        raise RuntimeError("Database connection is not available")

    changes = body.model_dump(exclude_unset=True)

    async with db_pool.pool.connection() as connection:
        if not await _layer_exists(connection, layer_id):
            return None

        assignments = []
        params = []

        if "geometry" in changes:
            geometry = changes["geometry"]

            if hasattr(geometry, "model_dump"):
                geometry = geometry.model_dump()

            async with connection.cursor() as cursor:
                await cursor.execute(
                    "SELECT geometry_type FROM layers WHERE id = %s",
                    (layer_id,),
                )
                layer = await cursor.fetchone()

            allowed_types = {
                "POINT": ["Point"],
                "LINESTRING": ["LineString"],
                "POLYGON": ["Polygon"],
                "GEOMETRY": [
                    "Point", "LineString", "Polygon",
                    "MultiPoint", "MultiLineString", "MultiPolygon",
                ],
            }

            if geometry["type"] not in allowed_types.get(layer[0], []):
                raise ValueError(
                    "Feature geometry type does not match layer geometry type"
                )

            assignments.append(
                """
                geom = ST_SetSRID(
                    ST_GeomFromGeoJSON(%s),
                    4326
                )
                """
            )
            params.append(json.dumps(geometry))

        if "properties" in changes:
            assignments.append("properties = %s")
            params.append(Jsonb(changes["properties"]))

        assignments.append("updated_at = NOW()")

        params.extend([layer_id, feature_id])

        query = f"""
            UPDATE features
            SET {", ".join(assignments)}
            WHERE layer_id = %s AND id = %s
            RETURNING id
        """

        async with connection.cursor() as cursor:
            await cursor.execute(query, tuple(params))
            row = await cursor.fetchone()

        if row is None:
            return None

        return await _get_feature(connection, layer_id, feature_id)


async def delete_feature(layer_id: str, feature_id: str):
    if db_pool.pool is None:
        raise RuntimeError("Database connection is not available")

    async with db_pool.pool.connection() as connection:
        async with connection.cursor() as cursor:
            await cursor.execute(
                """
                DELETE FROM features
                WHERE layer_id = %s AND id = %s
                RETURNING id::text
                """,
                (layer_id, feature_id),
            )
            row = await cursor.fetchone()

    if row is None:
        return None

    return {
        "id": row[0],
        "deleted": True,
    }
