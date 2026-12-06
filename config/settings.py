"""Application settings loaded from environment variables.

Values come from the process environment, optionally pre-loaded from a local
".env" file (which must stay out of Git). No credentials are hard-coded here.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from functools import lru_cache

from dotenv import load_dotenv

# Load .env if present; real environment variables always take priority.
load_dotenv(override=False)

_IDENTIFIER_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,62}$")


class ConfigError(RuntimeError):
    """Raised when required configuration is missing or invalid."""


def _identifier(name: str, default: str) -> str:
    """Read an SQL identifier (table/column/schema name) and validate it.

    Identifiers are later composed with psycopg.sql.Identifier, but we also
    reject anything that is not a plain name to fail fast on typos.
    """
    value = os.getenv(name, default).strip()
    if not _IDENTIFIER_RE.match(value):
        raise ConfigError(f"{name} must be a plain SQL identifier.")
    return value


def _float(name: str, default: float, minimum: float = 0.0) -> float:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        value = float(raw)
    except ValueError as exc:
        raise ConfigError(f"{name} must be a number.") from exc
    if not value > minimum:
        raise ConfigError(f"{name} must be > {minimum}.")
    return value


def _int(name: str, default: int, minimum: int = 0) -> int:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        value = int(raw)
    except ValueError as exc:
        raise ConfigError(f"{name} must be an integer.") from exc
    if value < minimum:
        raise ConfigError(f"{name} must be >= {minimum}.")
    return value


@dataclass(frozen=True)
class Settings:
    database_url: str | None
    db_host: str
    db_port: int
    db_name: str
    db_user: str
    db_password: str

    pool_min_size: int
    pool_max_size: int
    pool_timeout: int
    connect_timeout: int
    statement_timeout_ms: int

    db_schema: str
    neighborhoods_table: str
    services_table: str
    landcover_table: str
    geom_column: str
    ndvi_table: str
    lst_table: str

    # Raster layers (Task 4)
    landcover_raster_table: str
    ndvi_raster_table: str
    lst_raster_table: str
    landcover_classes_table: str
    raster_column: str
    landcover_max_bbox_deg2: float
    index_max_bbox_deg2: float

    def conninfo(self) -> str:
        """Return a libpq connection string (never log this value)."""
        if self.database_url:
            return self.database_url
        missing = [
            key
            for key, value in (
                ("DB_NAME", self.db_name),
                ("DB_USER", self.db_user),
            )
            if not value
        ]
        if missing:
            raise ConfigError(
                "Database is not configured. Set DATABASE_URL or "
                + ", ".join(missing)
                + " in the environment (.env)."
            )
        from psycopg.conninfo import make_conninfo

        return make_conninfo(
            host=self.db_host,
            port=self.db_port,
            dbname=self.db_name,
            user=self.db_user,
            password=self.db_password,
        )

    @property
    def is_configured(self) -> bool:
        return bool(self.database_url or (self.db_name and self.db_user))


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    pool_min = _int("DB_POOL_MIN_SIZE", 1, 0)
    pool_max = _int("DB_POOL_MAX_SIZE", 10, 1)
    if pool_min > pool_max:
        raise ConfigError("DB_POOL_MIN_SIZE must not exceed DB_POOL_MAX_SIZE.")

    return Settings(
        database_url=os.getenv("DATABASE_URL") or None,
        db_host=os.getenv("DB_HOST", "localhost"),
        db_port=_int("DB_PORT", 5432, 1),
        db_name=os.getenv("DB_NAME", ""),
        db_user=os.getenv("DB_USER", ""),
        db_password=os.getenv("DB_PASSWORD", ""),
        pool_min_size=pool_min,
        pool_max_size=pool_max,
        pool_timeout=_int("DB_POOL_TIMEOUT", 10, 1),
        connect_timeout=_int("DB_CONNECT_TIMEOUT", 5, 1),
        statement_timeout_ms=_int("DB_STATEMENT_TIMEOUT_MS", 15000, 100),
        db_schema=_identifier("DB_SCHEMA", "public"),
        neighborhoods_table=_identifier("DB_NEIGHBORHOODS_TABLE", "neighborhoods"),
        services_table=_identifier("DB_SERVICES_TABLE", "services"),
        landcover_table=_identifier("DB_LANDCOVER_TABLE", "landcover"),
        geom_column=_identifier("DB_GEOM_COLUMN", "geom"),
        ndvi_table=_identifier("DB_NDVI_TABLE", "ndvi_zonal_stats"),
        lst_table=_identifier("DB_LST_TABLE", "lst_zonal_stats"),
        landcover_raster_table=_identifier("DB_LANDCOVER_RASTER_TABLE", "landcover_raster"),
        ndvi_raster_table=_identifier("DB_NDVI_RASTER_TABLE", "ndvi_raster"),
        lst_raster_table=_identifier("DB_LST_RASTER_TABLE", "lst_raster"),
        landcover_classes_table=_identifier("DB_LANDCOVER_CLASSES_TABLE", "landcover_classes"),
        raster_column=_identifier("DB_RASTER_COLUMN", "rast"),
        landcover_max_bbox_deg2=_float("LANDCOVER_MAX_BBOX_DEG2", 0.25),
        index_max_bbox_deg2=_float("INDEX_MAX_BBOX_DEG2", 1.0),
    )


def reset_settings_cache() -> None:
    """Clear the cached settings (used by tests after changing env vars)."""
    get_settings.cache_clear()
