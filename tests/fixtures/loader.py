"""Seed/clear the independent Task 12 fixtures in the dedicated spatial_test_db.

Used only by tests marked ``postgis``. The seeder is idempotent: it removes any
previous ``T12 %`` rows (features cascade with their layers) before inserting,
and ``clear_fixtures`` removes exactly those rows again afterwards.
"""
import json
from pathlib import Path

import psycopg

DATA_DIR = Path(__file__).with_name("data")
LAYER_NAME_PREFIX = "T12 "

# Counts asserted by tests; keep data/layers.json in sync with these.
HOSPITALS_TOTAL = 12
HOSPITALS_INSIDE_BBOX = 8
PHARMACY_TOTAL = 3
PHARMACY_INSIDE_BBOX = 2
PARKS_TOTAL = 2
STREETS_TOTAL = 2

# Central test bounding box (west, south, east, north) around the seeded points.
TEST_BBOX = (51.30, 35.62, 51.40, 35.72)
LAYER_SOURCE_DATE = "2021-09-14"


def _load_layers():
    with open(DATA_DIR / "layers.json", encoding="utf-8") as stream:
        return json.load(stream)


def clear_fixtures(database_url):
    """Delete only the layers created by this fixture set (features cascade)."""
    with psycopg.connect(database_url, connect_timeout=5) as connection:
        connection.execute("DELETE FROM layers WHERE name LIKE %s",
                           (LAYER_NAME_PREFIX + "%",))


def seed_fixtures(database_url) -> dict:
    """Insert fixture layers/features; return {layer_name: layer_id}."""
    layers = _load_layers()
    ids = {}
    with psycopg.connect(database_url, connect_timeout=5) as connection:
        connection.execute("DELETE FROM layers WHERE name LIKE %s",
                           (LAYER_NAME_PREFIX + "%",))
        for layer in layers:
            row = connection.execute(
                """
                INSERT INTO layers (name, title, description, geometry_type,
                                    source, source_date, srid)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                RETURNING id
                """,
                (layer["name"], layer["title"], layer["description"],
                 layer["geometry_type"], layer["source"], layer["source_date"],
                 layer["srid"]),
            ).fetchone()
            layer_id = row[0]
            ids[layer["name"]] = layer_id
            for feature in layer["features"]:
                connection.execute(
                    """
                    INSERT INTO features (layer_id, properties, geom)
                    VALUES (%s, %s, ST_SetSRID(ST_GeomFromGeoJSON(%s), 4326))
                    """,
                    (layer_id, json.dumps(feature["properties"]),
                     json.dumps(feature["geometry"])),
                )
    return ids
