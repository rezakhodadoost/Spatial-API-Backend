"""Prepare only the explicitly configured, dedicated PostGIS test database."""
import argparse
from pathlib import Path

import psycopg
from dotenv import dotenv_values
from psycopg.conninfo import conninfo_to_dict, make_conninfo

ROOT = Path(__file__).resolve().parents[1]
DB_NAME = "spatial_test_db"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--create", action="store_true",
                        help="Create spatial_test_db via the postgres maintenance database if absent.")
    args = parser.parse_args()
    env_file = ROOT / ".env.test"
    if not env_file.is_file():
        parser.exit(1, "Copy .env.test.example to .env.test and set DATABASE_URL first.\n")
    url = dotenv_values(env_file).get("DATABASE_URL")
    try:
        valid = url and conninfo_to_dict(url).get("dbname") == DB_NAME
    except psycopg.Error:
        valid = False
    if not valid:
        parser.exit(1, "DATABASE_URL must explicitly name spatial_test_db.\n")

    try:
        if args.create:
            with psycopg.connect(make_conninfo(url, dbname="postgres"),
                                 autocommit=True, connect_timeout=5) as admin:
                if not admin.execute("SELECT 1 FROM pg_database WHERE datname = %s",
                                     (DB_NAME,)).fetchone():
                    admin.execute("CREATE DATABASE spatial_test_db")

        with psycopg.connect(url, connect_timeout=5) as connection:
            if connection.execute("SELECT current_database()").fetchone()[0] != DB_NAME:
                parser.exit(1, "Refusing to apply migrations outside spatial_test_db.\n")
            connection.execute("CREATE EXTENSION IF NOT EXISTS postgis")
            for migration in sorted((ROOT / "backend/db/migrations").glob("*.sql")):
                connection.execute(migration.read_text(encoding="utf-8-sig"), prepare=False)
            version = connection.execute("SELECT PostGIS_Version()").fetchone()[0]
    except psycopg.Error as error:
        # Avoid echoing DSNs, passwords or connection details.
        parser.exit(1, f"Test database setup failed ({type(error).__name__}). "
                       "Check PostgreSQL, .env.test and database privileges.\n")
    print(f"{DB_NAME} ready (PostGIS {version}).")


if __name__ == "__main__":
    main()
