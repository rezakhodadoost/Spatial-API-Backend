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

## Observed GitHub Actions evidence

[Run 51761961008](https://github.com/rezakhodadoost/Spatial-API-Backend/actions/runs/51761961008) (source commit `dce98e2`):
- 14 independent unit tests passed.
- 42 integration/synthetic raster tests passed; two real-data-specific NDVI/LST statistics tests deselected.
- Combined line coverage: **62%** (1,015 of 1,639 measured executable statements); independent suite alone: 19%.
- Docker build, migrations, live readiness, API CRUD/filtering/simplification/distance, request IDs, schema validation and benchmark completed.
- The first Docker CI failed due to missing Rasterio system library; corrected in commit `dee6bc1`.
- One intermediate Integration run had an import failure masked by a pipe; the pytest path was corrected, actual 42-pass output verified, and the workflow hardened with bash pipefail in commit `2a7c19c`.

[Download the verification artifact](https://github.com/rezakhodadoost/Spatial-API-Backend/actions/runs/51761961008/artifacts/17839546031) containing coverage, pytest results, live schema and measured benchmark.

The 62% report is for the executed combined suites, not a guarantee of total branch or production-data coverage. Historical Mock tests and the two dataset-specific tests remain to be reconciled/run on supplied real data.
