import json
from pathlib import Path
from datetime import date

import psycopg
from psycopg.types.json import Jsonb

from backend.config.settings import settings


INPUT_FILE = Path("data/processed/vector/services/tehran_services.geojson")

LAYER_NAME = "tehran_services"
SOURCE_DATE = date(2026, 12, 8)


def load_and_validate_features():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(INPUT_FILE)

    with INPUT_FILE.open("r", encoding="utf-8") as file:
        data = json.load(file)

    if data.get("type") != "FeatureCollection":
        raise ValueError("Input must be a GeoJSON FeatureCollection")

    features = data.get("features", [])

    if not features:
        raise ValueError("No features found in GeoJSON")

    rows = []

    for index, feature in enumerate(features, start=1):
        geometry = feature.get("geometry")
        properties = feature.get("properties") or {}

        if not geometry or geometry.get("type") != "Point":
            raise ValueError(f"Feature {index} is not a Point")

        coordinates = geometry.get("coordinates")

        if not isinstance(coordinates, list) or len(coordinates) < 2:
            raise ValueError(f"Invalid coordinates in feature {index}")

        lon, lat = coordinates[:2]

        if not (-180 <= lon <= 180 and -90 <= lat <= 90):
            raise ValueError(f"Coordinates out of range in feature {index}")

        if not properties.get("osm_id"):
            raise ValueError(f"Missing osm_id in feature {index}")

        if not properties.get("fclass"):
            raise ValueError(f"Missing fclass in feature {index}")

        rows.append((
            Jsonb(properties),
            json.dumps(geometry),
        ))

    return rows


def import_services():
    if not settings.DATABASE_URL:
        raise RuntimeError("DATABASE_URL is not configured")

    print("1. Loading and validating GeoJSON...")
    rows = load_and_validate_features()

    print("Validated features:", len(rows))

    with psycopg.connect(settings.DATABASE_URL) as conn:
        with conn.cursor() as cursor:

            cursor.execute(
                """
                SELECT id, geometry_type
                FROM layers
                WHERE name = %s
                """,
                (LAYER_NAME,),
            )

            existing_layer = cursor.fetchone()

            if existing_layer:
                layer_id, geometry_type = existing_layer

                if geometry_type != "POINT":
                    raise RuntimeError(
                        f"Existing layer has incompatible geometry type: "
                        f"{geometry_type}"
                    )

                cursor.execute(
                    """
                    SELECT COUNT(*)
                    FROM features
                    WHERE layer_id = %s
                    """,
                    (layer_id,),
                )

                existing_count = cursor.fetchone()[0]

                if existing_count > 0:
                    raise RuntimeError(
                        f"Services layer already contains {existing_count} "
                        "features. Import cancelled to prevent duplicates."
                    )

            else:
                cursor.execute(
                    """
                    INSERT INTO layers (
                        name,
                        title,
                        description,
                        geometry_type,
                        source,
                        source_date,
                        srid
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    RETURNING id
                    """,
                    (
                        LAYER_NAME,
                        "Tehran Services",
                        "Point locations of services and POIs within Tehran",
                        "POINT",
                        "OpenStreetMap Geofabrik Iran extract (ODbL 1.0)",
                        SOURCE_DATE,
                        4326,
                    ),
                )

                layer_id = cursor.fetchone()[0]

            print("2. Importing features into PostGIS...")
            print("Layer ID:", layer_id)

            cursor.executemany(
                """
                INSERT INTO features (
                    layer_id,
                    properties,
                    geom
                )
                VALUES (
                    %s,
                    %s,
                    ST_SetSRID(
                        ST_GeomFromGeoJSON(%s),
                        4326
                    )
                )
                """,
                [
                    (layer_id, properties, geometry)
                    for properties, geometry in rows
                ],
            )

            cursor.execute(
                """
                SELECT
                    COUNT(*),
                    COUNT(*) FILTER (
                        WHERE NOT ST_IsValid(geom)
                    ),
                    COUNT(*) FILTER (
                        WHERE ST_SRID(geom) <> 4326
                    ),
                    COUNT(*) FILTER (
                        WHERE GeometryType(geom) <> 'POINT'
                    ),
                    COUNT(DISTINCT properties->>'osm_id')
                FROM features
                WHERE layer_id = %s
                """,
                (layer_id,),
            )

            total, invalid, wrong_srid, non_points, unique_osm_ids = (
                cursor.fetchone()
            )

    print("\n" + "=" * 50)
    print("SERVICES IMPORT COMPLETED")
    print("=" * 50)
    print("Layer ID:", layer_id)
    print("Inserted:", len(rows))
    print("Total in database:", total)
    print("Invalid geometries:", invalid)
    print("Wrong SRID:", wrong_srid)
    print("Non-Point geometries:", non_points)
    print("Unique OSM IDs:", unique_osm_ids)
    print("Repeated OSM ID records:", total - unique_osm_ids)


if __name__ == "__main__":
    import_services()
