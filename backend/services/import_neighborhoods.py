
import json
from pathlib import Path

from psycopg.types.json import Jsonb

from backend.config.settings import settings


INPUT_FILE = Path("data/processed/vector/tehran_neighborhoods.geojson")

LAYER_NAME = "tehran_neighborhoods"


def import_neighborhoods():
    if not settings.DATABASE_URL:
        raise RuntimeError("DATABASE_URL is not configured")

    if not INPUT_FILE.exists():
        raise FileNotFoundError(INPUT_FILE)

    with INPUT_FILE.open("r", encoding="utf-8") as file:
        data = json.load(file)

    features = data.get("features", [])

    if not features:
        raise ValueError("No features found in GeoJSON")

    with __import__("psycopg").connect(settings.DATABASE_URL) as conn:
        with conn.cursor() as cursor:

            cursor.execute(
                """
                SELECT id
                FROM layers
                WHERE name = %s
                """,
                (LAYER_NAME,),
            )
            existing_layer = cursor.fetchone()

            if existing_layer:
                layer_id = existing_layer[0]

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
                        f"Layer already contains {existing_count} features. "
                        "Import cancelled to prevent duplicates."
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
                        srid
                    )
                    VALUES (%s, %s, %s, %s, %s, %s)
                    RETURNING id
                    """,
                    (
                        LAYER_NAME,
                        "Tehran Neighborhoods",
                        "Neighborhood boundaries of Tehran",
                        "POLYGON",
                        "GitHub: sadegh-khan/tehran-map-geojson",
                        4326,
                    ),
                )
                layer_id = cursor.fetchone()[0]

            inserted_count = 0

            for feature in features:
                geometry = feature.get("geometry")
                properties = feature.get("properties") or {}

                if not geometry:
                    raise ValueError("Feature without geometry found")
                cursor.execute(
                    """
                    INSERT INTO features (
                        layer_id,
                        properties,
                        geom
                    )
                    VALUES (
                        %s,
                        %s,
                        ST_Force2D(
                            ST_SetSRID(
                                ST_GeomFromGeoJSON(%s),
                                4326
                            )
                        )
                    )
                    """,
                    (
                        layer_id,
                        Jsonb(properties),
                        json.dumps(geometry),
                    ),
                )

                inserted_count += 1

            cursor.execute(
                """
                SELECT
                    COUNT(*),
                    COUNT(*) FILTER (
                        WHERE NOT ST_IsValid(geom)
                    ),
                    COUNT(*) FILTER (
                        WHERE ST_SRID(geom) <> 4326
                    )
                FROM features
                WHERE layer_id = %s
                """,
                (layer_id,),
            )

            total, invalid, wrong_srid = cursor.fetchone()

        conn.commit()

    print("IMPORT SUCCESS")
    print("LAYER ID:", layer_id)
    print("INSERTED:", inserted_count)
    print("TOTAL IN DATABASE:", total)
    print("INVALID GEOMETRIES:", invalid)
    print("WRONG SRID:", wrong_srid)


if __name__ == "__main__":
    import_neighborhoods()
