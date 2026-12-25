
import json

from psycopg.rows import dict_row

from backend.db import pool as db_pool
from backend.services.landcover.landcover_service import (
    get_landcover_at_point,
)
from backend.services.ndvi.ndvi_service import get_ndvi_at_point
from backend.services.lst.lst_service import get_lst_at_point
NEIGHBORHOOD_LAYER_NAME = "tehran_neighborhoods"
SERVICES_LAYER_NAME = "tehran_services"

async def get_context(
    lon: float,
    lat: float,
    radius: float = 500,
    services_limit: int = 10,
) -> dict:
    if db_pool.pool is None:
        raise RuntimeError("Database connection pool is not available")

    async with db_pool.pool.connection() as connection:
        async with connection.cursor(row_factory=dict_row) as cursor:

            # 1. Find the neighborhood containing the point.
            await cursor.execute(
                """
                SELECT
                    f.id,
                    ST_AsGeoJSON(f.geom)::jsonb AS geometry,
                    f.properties
                FROM features AS f
                JOIN layers AS l ON l.id = f.layer_id
                WHERE l.name = %s
                  AND ST_Covers(
                      f.geom,
                      ST_SetSRID(ST_MakePoint(%s, %s), 4326)
                  )
                LIMIT 1
                """,
            (NEIGHBORHOOD_LAYER_NAME, lon, lat),
            )

            neighborhood_row = await cursor.fetchone()

            neighborhood = None
            if neighborhood_row:
                neighborhood = {
                    "id": neighborhood_row["id"],
                    "geometry": neighborhood_row["geometry"],
                    "properties": neighborhood_row["properties"] or {},
                }

            # 2. Find nearby services.
            await cursor.execute(
                """
                SELECT
                    f.id,
                    ST_AsGeoJSON(f.geom)::jsonb AS geometry,
                    f.properties,
                    ST_Distance(
                        f.geom::geography,
                        ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography
                    ) AS distance_m
                FROM features AS f
                JOIN layers AS l ON l.id = f.layer_id
                WHERE l.name = %s
                AND ST_DWithin(
                    f.geom::geography,
                    ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography,
                    %s
                )
                ORDER BY distance_m, f.id
                LIMIT %s
                """,
                (
                    lon,
                    lat,
                    SERVICES_LAYER_NAME,
                    lon,
                    lat,
                    radius,
                    services_limit,
                ),
            )

            service_rows = await cursor.fetchall()

            services = []
            for row in service_rows:
                properties = row["properties"] or {}
                properties["distance_m"] = round(
                    float(row["distance_m"]), 2
                )

                services.append({
                    "type": "Feature",
                    "id": str(row["id"]),
                    "geometry": row["geometry"],
                    "properties": properties,
                })

    # 3. Read raster values independently.
    def read_raster_value(function, name):
        try:
            return {
                "status": "success",
                "data": function(lon=lon, lat=lat),
            }
        except ValueError as exc:
            return {
                "status": "unavailable",
                "data": None,
                "message": str(exc),
            }
        except FileNotFoundError:
            return {
                "status": "unavailable",
                "data": None,
                "message": f"{name} raster not found",
            }

    landcover = read_raster_value(
        get_landcover_at_point, "Landcover"
    )
    ndvi = read_raster_value(get_ndvi_at_point, "NDVI")
    lst = read_raster_value(get_lst_at_point, "LST")

    return {
        "location": {
            "lon": lon,
            "lat": lat,
        },
        "neighborhood": neighborhood,
        "landcover": landcover,
        "ndvi": ndvi,
        "lst": lst,
        "nearby_services": {
            "type": "FeatureCollection",
            "features": services,
            "meta": {
                "radius_m": radius,
                "limit": services_limit,
                "count": len(services),
            },
        },
    }
