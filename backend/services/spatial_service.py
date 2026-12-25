
import json

from psycopg.rows import dict_row

from backend.db import pool as db_pool


def _geometry_dict(geometry):
    if hasattr(geometry, "model_dump"):
        return geometry.model_dump()
    return geometry


def _feature(row):
    geometry = row["geometry"]

    if isinstance(geometry, str):
        geometry = json.loads(geometry)

    return {
        "type": "Feature",
        "id": str(row["id"]),
        "geometry": geometry,
        "properties": {**(row["properties"] or {}), **({"distance_m": float(row["distance_m"])} if "distance_m" in row else {})},
    }


async def _layer_exists(connection, layer_id):
    async with connection.cursor() as cursor:
        await cursor.execute(
            "SELECT 1 FROM layers WHERE id = %s",
            (layer_id,),
        )
        return await cursor.fetchone() is not None


async def _features_query(query, params):
    if db_pool.pool is None:
        raise RuntimeError("Database connection is not available")

    async with db_pool.pool.connection() as connection:
        async with connection.cursor(row_factory=dict_row) as cursor:
            await cursor.execute(query, params)
            rows = await cursor.fetchall()

    return [_feature(row) for row in rows]


async def nearby(
    lat: float,
    lng: float,
    radius: float,
    layer_id: str | None = None,
    category: str | None = None,
    limit: int = 50,
    offset: int = 0,
):
    if db_pool.pool is None:
        raise RuntimeError("Database connection is not available")

    async with db_pool.pool.connection() as connection:
        if layer_id is not None and not await _layer_exists(
            connection, layer_id
        ):
            return None

    conditions = [
        """
        ST_DWithin(
            f.geom::geography,
            ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography,
            %s
        )
        """
    ]
    params = [lng, lat, radius]

    if layer_id is not None:
        conditions.append("f.layer_id = %s")
        params.append(layer_id)

    if category is not None:
        conditions.append("f.properties ->> 'category' = %s")
        params.append(category)

    where_clause = " AND ".join(conditions)

    count_query = f"""
        SELECT COUNT(*)
        FROM features f
        WHERE {where_clause}
    """

    async with db_pool.pool.connection() as connection:
        async with connection.cursor() as cursor:
            await cursor.execute(count_query, tuple(params))
            total = (await cursor.fetchone())[0]

    query = f"""
        SELECT
            f.id::text AS id,
            ST_AsGeoJSON(f.geom) AS geometry,
            f.properties,
            ST_Distance(f.geom::geography,
                ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography) AS distance_m
        FROM features f
        WHERE {where_clause}
        ORDER BY distance_m, f.id
        LIMIT %s OFFSET %s
    """

    rows = await _features_query(
        query,
        tuple([lng, lat] + params + [limit, offset]),
    )

    return {
        "data": {
            "type": "FeatureCollection",
            "features": rows,
        },
        "meta": {
            "count": len(rows),
            "total": total,
            "limit": limit,
            "offset": offset,
        },
    }


async def nearest(
    lat: float,
    lng: float,
    layer_id: str | None = None,
    k: int = 1,
):
    if db_pool.pool is None:
        raise RuntimeError("Database connection is not available")

    async with db_pool.pool.connection() as connection:
        if layer_id is not None and not await _layer_exists(
            connection, layer_id
        ):
            return None

    where_clause = "WHERE layer_id = %s" if layer_id is not None else ""
    params = [layer_id] if layer_id is not None else []

    count_query = f"""
        SELECT COUNT(*)
        FROM features
        {where_clause}
    """

    async with db_pool.pool.connection() as connection:
        async with connection.cursor() as cursor:
            await cursor.execute(count_query, tuple(params))
            total = (await cursor.fetchone())[0]

    query = f"""
        SELECT
            id::text AS id,
            ST_AsGeoJSON(geom) AS geometry,
            properties,
            ST_Distance(geom::geography,
                ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography) AS distance_m
        FROM features
        {where_clause}
        ORDER BY distance_m, id
        LIMIT %s
    """

    rows = await _features_query(
        query,
        tuple([lng, lat] + params + [k]),
    )

    return {
        "data": {
            "type": "FeatureCollection",
            "features": rows,
        },
        "meta": {
            "count": len(rows),
            "total": total,
            "limit": k,
            "offset": 0,
        },
    }


async def _spatial_filter(body, operation):
    if db_pool.pool is None:
        raise RuntimeError("Database connection is not available")

    geometry = json.dumps(_geometry_dict(body.geometry))

    async with db_pool.pool.connection() as connection:
        if body.layer_id is not None:
            if not await _layer_exists(connection, body.layer_id):
                return None

    conditions = [
        f"""
        {operation}(
            geom,
            ST_SetSRID(ST_GeomFromGeoJSON(%s), 4326)
        )
        """
    ]
    params = [geometry]

    if body.layer_id is not None:
        conditions.append("layer_id = %s")
        params.append(body.layer_id)

    where_clause = " AND ".join(conditions)

    count_query = f"""
        SELECT COUNT(*)
        FROM features
        WHERE {where_clause}
    """

    async with db_pool.pool.connection() as connection:
        async with connection.cursor() as cursor:
            await cursor.execute(count_query, tuple(params))
            total = (await cursor.fetchone())[0]

    query = f"""
        SELECT
            id::text AS id,
            ST_AsGeoJSON(geom) AS geometry,
            properties
        FROM features
        WHERE {where_clause}
        ORDER BY id
        LIMIT %s OFFSET %s
    """

    rows = await _features_query(
        query,
        tuple(params + [body.limit, body.offset]),
    )

    return {
        "data": {
            "type": "FeatureCollection",
            "features": rows,
        },
        "meta": {
            "count": len(rows),
            "total": total,
            "limit": body.limit,
            "offset": body.offset,
        },
    }


async def within(body):
    return await _spatial_filter(body, "ST_Within")


async def intersects(body):
    return await _spatial_filter(body, "ST_Intersects")


async def distance(from_lat, from_lng, to_lat, to_lng):
    if db_pool.pool is None:
        raise RuntimeError("Database connection is not available")

    query = """
        SELECT ST_Distance(
            ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography,
            ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography
        )
    """

    async with db_pool.pool.connection() as connection:
        async with connection.cursor() as cursor:
            await cursor.execute(
                query,
                (from_lng, from_lat, to_lng, to_lat),
            )
            distance_m = float((await cursor.fetchone())[0])

    return {
        "data": {
            "distance_m": distance_m,
            "distance_km": round(distance_m / 1000, 3),
            "method": "geography",
        }
    }


async def buffer(body):
    if db_pool.pool is None:
        raise RuntimeError("Database connection is not available")

    geometry = json.dumps(_geometry_dict(body.geometry))

    query = """
        WITH buffered AS (
            SELECT ST_Buffer(
                ST_SetSRID(
                    ST_GeomFromGeoJSON(%s),
                    4326
                )::geography,
                %s,
                %s
            ) AS geom
        )
        SELECT
            ST_AsGeoJSON(geom) AS geometry,
            ST_Area(geom::geography) AS area_m2
        FROM buffered
    """

    async with db_pool.pool.connection() as connection:
        async with connection.cursor(row_factory=dict_row) as cursor:
            await cursor.execute(
                query,
                (
                    geometry,
                    body.distance,
                    f"quad_segs={body.segments}",
                ),
            )
            row = await cursor.fetchone()

    result_geometry = row["geometry"]

    if isinstance(result_geometry, str):
        result_geometry = json.loads(result_geometry)

    return {
        "data": {
            "type": "Feature",
            "geometry": result_geometry,
            "properties": {
                "distance_m": body.distance,
                "area_m2": float(row["area_m2"]),
            },
        }
    }
