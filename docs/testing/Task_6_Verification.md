# Task 6 verification — 2026-12-25

## Executed locally
```bash
python -m unittest tests.test_delivery_smoke tests.test_task6_regressions -v
python -m compileall -q backend scripts tests
```

**14 independent tests passed.** Python 3.12.16; FastAPI and Pydantic installed. A Starlette TestClient deprecation warning was observed, not a test failure.

Covered: finite GeoJSON positions, ring closure, polygon-only within, create/update properties, malformed JSON 400, invalid fields 422, method error/Allow header, TTL cache expiry and file change invalidation, cache copy isolation, Request ID and sanitized 500 logs, and OpenAPI response headers.

## Pending
PostGIS, Docker, pytest, psycopg, rasterio and pyproj were unavailable locally; installing missing packages failed. Full application startup, real integration, coverage and EXPLAIN results cannot be certified here. The CI workflow and scripts/smoke_api.py provide the next runnable verification path. Use a disposable spatial_test_db and authorized rasters for the existing integration suite.

Coverage after installing dependencies:
```bash
python -m pip install coverage
python -m coverage run --source=backend -m unittest tests.test_delivery_smoke tests.test_task6_regressions
python -m coverage report -m
```

Historical reports describe the Mock baseline, not this run.
