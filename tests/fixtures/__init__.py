"""Task 12 (Erfan): independent, deterministic test data for PostGIS integration tests.

The JSON files under ``data/`` are self-contained Tehran-based fixtures with a
``T12 `` name prefix. They never depend on imported production datasets, and the
seeder cleans up exactly what it created, so runs are repeatable and isolated.
"""
