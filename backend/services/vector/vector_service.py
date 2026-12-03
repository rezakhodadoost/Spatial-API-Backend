
from psycopg.rows import dict_row

from backend.db import pool as db_pool


GEOMETRY_MAPPING = {
    "Point": "POINT",
    "LineString": "LINESTRING",
    "Polygon": "POLYGON",
    "Mixed": "GEOMETRY",
}


def _validate_geometry_type(geometry_type: str | None) -> str | None:
    if geometry_type is None:
        return None

    if geometry_type not in GEOMETRY_MAPPING:
        raise ValueError("Invalid geometry type")

    return GEOMETRY_MAPPING[geometry_type]


async def get_layers_from_db(
    limit: int = 20,
    offset: int = 0,
    geometry_type: str | None = None,
) -> dict:

    if db_pool.pool is None:
        raise RuntimeError("Database connection is not available")

    db_geometry_type = _validate_geometry_type(geometry_type)

    filter_query = """
        WHERE (%s::VARCHAR IS NULL OR l.geometry_type = %s)
    """

    count_query = f"""
        SELECT COUNT(*)::int AS total
        FROM layers AS l
        {filter_query};
    """

    data_query = f"""
        SELECT
            l.id::text AS id,
            l.name,
            l.description,

            CASE
                WHEN l.geometry_type = 'POINT' THEN 'Point'
                WHEN l.geometry_type = 'LINESTRING' THEN 'LineString'
                WHEN l.geometry_type = 'POLYGON' THEN 'Polygon'
                ELSE 'Mixed'
            END AS geometry_type,

            l.srid,
            stats.feature_count,
            stats.bbox,
            l.created_at::text AS created_at

        FROM layers AS l

        LEFT JOIN LATERAL (
            SELECT
                COUNT(*)::int AS feature_count,
                CASE
                    WHEN COUNT(*) = 0 THEN NULL
                    ELSE ARRAY[
                        ST_XMin(ST_Extent(f.geom)::box3d),
                        ST_YMin(ST_Extent(f.geom)::box3d),
                        ST_XMax(ST_Extent(f.geom)::box3d),
                        ST_YMax(ST_Extent(f.geom)::box3d)
                    ]
                END AS bbox
            FROM features AS f
            WHERE f.layer_id = l.id
        ) AS stats ON TRUE

        {filter_query}

        ORDER BY l.id
        LIMIT %s OFFSET %s;
    """

    async with db_pool.pool.connection() as connection:

        async with connection.cursor(row_factory=dict_row) as cursor:

            await cursor.execute(
                count_query,
                (db_geometry_type, db_geometry_type),
            )
            count_row = await cursor.fetchone()
            total = count_row["total"]

            await cursor.execute(
                data_query,
                (
                    db_geometry_type,
                    db_geometry_type,
                    limit,
                    offset,
                ),
            )

            rows = await cursor.fetchall()

    return {
        "data": [dict(row) for row in rows],
        "meta": {
            "count": len(rows),
            "total": total,
            "limit": limit,
            "offset": offset,
        },
    }


async def get_layer_from_db(layer_id: int) -> dict | None:

    if db_pool.pool is None:
        raise RuntimeError("Database connection is not available")

    query = """
        SELECT
            l.id::text AS id,
            l.name,
            l.description,

            CASE
                WHEN l.geometry_type = 'POINT' THEN 'Point'
                WHEN l.geometry_type = 'LINESTRING' THEN 'LineString'
                WHEN l.geometry_type = 'POLYGON' THEN 'Polygon'
                ELSE 'Mixed'
            END AS geometry_type,

            l.srid,
            stats.feature_count,
            stats.bbox,
            l.created_at::text AS created_at

        FROM layers AS l

        LEFT JOIN LATERAL (
            SELECT
                COUNT(*)::int AS feature_count,
                CASE
                    WHEN COUNT(*) = 0 THEN NULL
                    ELSE ARRAY[
                        ST_XMin(ST_Extent(f.geom)::box3d),
                        ST_YMin(ST_Extent(f.geom)::box3d),
                        ST_XMax(ST_Extent(f.geom)::box3d),
                        ST_YMax(ST_Extent(f.geom)::box3d)
                    ]
                END AS bbox
            FROM features AS f
            WHERE f.layer_id = l.id
        ) AS stats ON TRUE

        WHERE l.id = %s;
    """

    async with db_pool.pool.connection() as connection:
        async with connection.cursor(row_factory=dict_row) as cursor:
            await cursor.execute(query, (layer_id,))
            row = await cursor.fetchone()

    return dict(row) if row else None


async def create_layer_in_db(body) -> dict:

    if db_pool.pool is None:
        raise RuntimeError("Database connection is not available")

    geometry_type = _validate_geometry_type(body.geometry_type)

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


async def delete_layer_from_db(layer_id: int) -> dict | None:

    if db_pool.pool is None:
        raise RuntimeError("Database connection is not available")

    async with db_pool.pool.connection() as connection:

        async with connection.cursor(row_factory=dict_row) as cursor:

            # Lock the layer row to prevent concurrent changes
            await cursor.execute(
                """
                SELECT id
                FROM layers
                WHERE id = %s
                FOR UPDATE;
                """,
                (layer_id,),
            )

            layer = await cursor.fetchone()

            if layer is None:
                return None

            # Count features before cascading deletion
            await cursor.execute(
                """
                SELECT COUNT(*)::int AS deleted_features
                FROM features
                WHERE layer_id = %s;
                """,
                (layer_id,),
            )

            count_row = await cursor.fetchone()
            deleted_features = count_row["deleted_features"]

            # Delete layer; related features are cascade-deleted
            await cursor.execute(
                """
                DELETE FROM layers
                WHERE id = %s
                RETURNING id::text AS id;
                """,
                (layer_id,),
            )

            deleted_layer = await cursor.fetchone()

    if deleted_layer is None:
        return None

    return {
        "id": deleted_layer["id"],
        "deleted": True,
        "deleted_features": deleted_features,
    }
