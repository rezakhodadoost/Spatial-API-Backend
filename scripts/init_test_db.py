"""Create the reference schema and load SYNTHETIC test fixtures.

Usage (throwaway/test database ONLY):
    python -m scripts.init_test_db            # uses TEST_DATABASE_URL
    python -m scripts.init_test_db --with-zonal

This script refuses to run unless TEST_DATABASE_URL is set, so it cannot be
pointed at the real database by accident through DATABASE_URL.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import psycopg
from dotenv import load_dotenv

SQL_DIR = Path(__file__).resolve().parent.parent / "sql"


def main() -> int:
    load_dotenv()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--with-raster", action="store_true", help="also create raster tables + synthetic raster fixtures (Task 4)")
    parser.add_argument("--with-zonal", action="store_true", help="also create optional NDVI/LST zonal tables (empty)")
    args = parser.parse_args()

    url = os.getenv("TEST_DATABASE_URL")
    if not url:
        print("TEST_DATABASE_URL is not set. Refusing to run.", file=sys.stderr)
        return 2

    files = ["schema.sql"]
    if args.with_zonal:
        files.append("schema_zonal_optional.sql")
    files.append("sample_data_TEST_ONLY.sql")
    if args.with_raster:
        files += ["schema_raster.sql", "sample_raster_TEST_ONLY.sql"]

    with psycopg.connect(url) as conn:
        for name in files:
            conn.execute((SQL_DIR / name).read_text(encoding="utf-8"))
            print(f"applied {name}")
        conn.commit()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
