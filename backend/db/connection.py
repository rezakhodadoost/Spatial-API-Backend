"""PostgreSQL/PostGIS connection pool and session helpers.

Design notes
------------
* One process-wide ``psycopg_pool.ConnectionPool`` (sync, because the routers
  are plain ``def`` functions that FastAPI runs in a threadpool).
* The pool is opened lazily on first use, so the app still starts when the
  database is down; ``/health`` can then report the database as unavailable
  instead of crashing the whole API.
* ``get_connection()`` hands out a connection that is ALWAYS returned to the
  pool afterwards (commit on success, rollback on error).
* Every connection is read-only by default: this API only reads spatial data.
"""

from __future__ import annotations

import atexit
import logging
import threading
from contextlib import contextmanager
from typing import Iterator

import psycopg
from psycopg import Connection
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool, PoolTimeout

from config.settings import ConfigError, get_settings

from backend.db.exceptions import (
    DatabaseError,
    DatabaseNotConfiguredError,
    DatabaseQueryError,
    DatabaseUnavailableError,
)

logger = logging.getLogger(__name__)

_pool: ConnectionPool | None = None
_pool_lock = threading.Lock()


def _configure_connection(conn: Connection) -> None:
    """Per-connection setup executed once when the pool creates a connection."""
    settings = get_settings()
    conn.read_only = True
    conn.autocommit = True  # let the statements below run outside a transaction
    conn.execute(f"SET statement_timeout = {int(settings.statement_timeout_ms)}")
    conn.autocommit = False


def init_pool() -> ConnectionPool:
    """Create and open the pool (idempotent, thread-safe)."""
    global _pool
    if _pool is not None:
        return _pool

    with _pool_lock:
        if _pool is not None:
            return _pool

        settings = get_settings()
        try:
            conninfo = settings.conninfo()
        except ConfigError as exc:
            raise DatabaseNotConfiguredError("Database is not configured.") from exc

        pool = ConnectionPool(
            conninfo=conninfo,
            min_size=settings.pool_min_size,
            max_size=settings.pool_max_size,
            timeout=settings.pool_timeout,
            kwargs={
                "row_factory": dict_row,
                "connect_timeout": settings.connect_timeout,
                "application_name": "spatial-api-backend",
            },
            configure=_configure_connection,
            open=False,
        )
        # open() without wait: do not block/raise at startup if the DB is down.
        pool.open(wait=False)
        _pool = pool
        return _pool


def close_pool() -> None:
    """Close the pool and release all connections (call on app shutdown)."""
    global _pool
    with _pool_lock:
        if _pool is not None:
            try:
                _pool.close()
            finally:
                _pool = None


atexit.register(close_pool)


@contextmanager
def get_connection() -> Iterator[Connection]:
    """Borrow a connection from the pool for the duration of a ``with`` block.

    Usage::

        with get_connection() as conn:
            rows = conn.execute("SELECT 1 AS ok").fetchall()

    Errors are translated into the DatabaseError hierarchy so routers never
    see driver exceptions (and never leak connection details).
    """
    pool = init_pool()
    try:
        with pool.connection() as conn:
            yield conn
    except DatabaseError:
        raise
    except PoolTimeout as exc:
        logger.error("DB pool timeout: no free connection")
        raise DatabaseUnavailableError("Database is temporarily unavailable.") from exc
    except psycopg.OperationalError as exc:
        # Covers refused connections, auth failures, server shutdown, and
        # statement timeouts (QueryCanceled is a subclass of OperationalError).
        if isinstance(exc, psycopg.errors.QueryCanceled):
            logger.error("DB statement timeout")
            raise DatabaseQueryError("Database query timed out.") from exc
        logger.error("DB operational error: %s", type(exc).__name__)
        raise DatabaseUnavailableError("Database is temporarily unavailable.") from exc
    except psycopg.Error as exc:
        logger.error("DB error: %s", type(exc).__name__)
        raise DatabaseQueryError("Database query failed.") from exc


def check_database() -> dict:
    """Lightweight status probe for the health endpoint.

    Never raises. Returns ``{"status": "up" | "down" | "not_configured",
    "postgis": <version or None>}``.
    """
    try:
        with get_connection() as conn:
            row = conn.execute("SELECT 1 AS ok").fetchone()
            ok = bool(row and row["ok"] == 1)
            try:
                postgis = conn.execute("SELECT PostGIS_Lib_Version() AS v").fetchone()["v"]
            except psycopg.Error:
                conn.rollback()
                postgis = None
        return {"status": "up" if ok else "down", "postgis": postgis}
    except DatabaseNotConfiguredError:
        return {"status": "not_configured", "postgis": None}
    except DatabaseError:
        return {"status": "down", "postgis": None}
