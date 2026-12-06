"""Database-layer exceptions.

Messages are deliberately generic: they must never contain hostnames, user
names, passwords, SQL text or driver error details. The original exception is
kept as ``__cause__`` for server-side logging only.
"""


class DatabaseError(Exception):
    """Base class for all database-layer errors."""


class DatabaseNotConfiguredError(DatabaseError):
    """Connection settings are missing."""


class DatabaseUnavailableError(DatabaseError):
    """The database cannot be reached or no pooled connection is free."""


class DatabaseQueryError(DatabaseError):
    """A query failed (bad schema, timeout, internal DB error, ...)."""


class DataIntegrityError(DatabaseError):
    """Stored data is inconsistent (e.g. mixed units/scales inside one observation)."""
