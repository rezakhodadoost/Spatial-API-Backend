# Coverage summary — Task 12 (Erfan Doosti)

Generated with `pytest-cov` on the **offline profile** (`python -m pytest --cov=backend`), i.e. without a PostGIS test database. Raw artifacts: [`coverage.xml`](coverage.xml) and [`coverage/html/index.html`](coverage/html/index.html).

**Totals (offline run): 185 passed, 67 skipped (PostGIS/raster-gated), 236 deselected (legacy_contract) — line coverage 47% (1869 statements, 990 missed).**
The `unittest` smoke suite (21 tests: `test_delivery_smoke`, `test_task6_regressions`, `test_prediction_service`) passes separately and is not included in these percentages.

## Fully covered in the offline profile

| Module | Stmts | Miss | Cover |
|---|---|---|---|
| `backend/main.py` (app assembly) | 43 | 0 | 100% |
| `backend/config/settings.py` | 8 | 0 | 100% |
| `backend/schemas/prediction.py` (request/record contract) | 65 | 0 | 100% |
| `backend/services/mock_data.py` | 3 | 0 | 100% |
| `backend/routers/prediction.py` | 29 | 1 | 97% |
| `backend/observability.py` (request-id/logging middleware) | 53 | 2 | 96% |
| `backend/prediction_guard.py` (transport guard) | 51 | 5 | 90% |
| `backend/openapi_docs.py` | 77 | 9 | 88% |
| `backend/schemas/models.py` (GeoJSON validation) | 186 | 30 | 84% |
| `backend/exception_handlers.py` (error envelope) | 37 | 11 | 70% |

The Task 12 additions target exactly these layers: schema validation, data conversion, the prediction catalog, bbox parsing, and the request-ID/logging middleware.

## Partially covered — code paths behind the database gate

These modules are exercised by `tests/test_api.py` and `tests/test_integration_postgis.py`, which require `spatial_test_db` (strict profile). Their uncovered lines are the database-success paths, not the validation paths:

| Module | Cover | Note |
|---|---|---|
| `backend/routers/features.py` | 51% | filter/pagination success paths are PostGIS-gated |
| `backend/routers/health.py`, `context.py` | 50–53% | readiness/context need a live pool |
| `backend/routers/spatial.py` | 42% | ST_* query paths PostGIS-gated |
| `backend/routers/layers.py` | 37% | CRUD success paths |
| raster routers/services (`ndvi`, `lst`, `landcover`, `rasters`) | 19–37% | require the authorized raster files |
| `backend/services/feature_service.py` | 28% | SQL branches exercised by strict profile |
| `backend/services/layer_service.py`, `import_*`, `db/test_connection.py` | 0% | operator/import utilities, run manually |

## What raises coverage to its practical maximum

```bash
cp .env.test.example .env.test       # DATABASE_URL must name spatial_test_db
python scripts/prepare_test_db.py --create
python -m pytest --require-postgis --require-rasters \
  --cov=backend --cov-report=term-missing
```

Running the strict profile on a configured test database executes `tests/test_integration_postgis.py` (endpoint tests on seeded `T12 %` fixture layers) plus the existing PostGIS suites, which is the intended way to cover the database paths. A skipped test is never counted as a success.
