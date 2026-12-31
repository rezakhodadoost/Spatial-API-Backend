# Testing Guide (Task 12 — Erfan Doosti)

This guide explains how the test suite for the Spatial API Backend is organised, how to run every profile, and where the Task 12 deliverables live.

## 1. Suite layout

| Path | Purpose | Profile |
|---|---|---|
| `tests/conftest.py` | Fixtures: offline client, PostGIS client, raster guards, results dump | shared |
| `tests/test_validation_unit.py` | **Task 12** — unit tests for date/coordinate/request validation and bbox parsing | fast (offline) |
| `tests/test_services_unit.py` | **Task 12** — unit tests for service logic, feature conversion, prediction catalog | fast (offline) |
| `tests/test_middleware_request_id.py` | **Task 12** — X-Request-ID contract, structured logs, level mapping, redaction | fast (offline) |
| `tests/test_simplification_limit.py` | **Task 12** — pagination/limit/simplify/bbox parameter boundaries before the DB gate | fast (offline) |
| `tests/test_integration_postgis.py` | **Task 12** — end-to-end endpoint tests on the seeded fixture layers | `postgis` |
| `tests/fixtures/` | **Task 12** — independent deterministic fixture data (`T12 %` layers) + seeder | `postgis` |
| `tests/test_task6_regressions.py` | Cache, correlation, OpenAPI enrichment regressions (unittest) | smoke |
| `tests/test_delivery_smoke.py` | Schema/geometry delivery smoke checks (unittest) | smoke |
| `tests/test_prediction_service.py`, `tests/test_prediction_endpoint.py` | GeoAI prediction guard + endpoint | fast |
| `tests/test_api.py`, `tests/test_filters_pagination.py`, `tests/test_feature_collection.py`, `tests/test_error_format.py`, `tests/test_cases.py` | Existing suites (PostGIS-gated or `legacy_contract`) | see markers |

Markers (`pytest.ini`): `postgis` (needs the dedicated test DB), `legacy_contract` (deselected by default), `known_issue` (strict xfail tied to `Issues_Log.md`), `pending_feature`.

## 2. Quick start

```bash
python -m pip install -r requirements.txt -r requirements-dev.txt
python -m pytest -ra                      # fast profile: unit + offline HTTP tests
```

No database is touched in this profile: PostGIS tests skip, offline tests never open a pool, and the normal `.env` is never read by the tests.

## 3. Profiles

### 3.1 Fast profile (default, no database)

```bash
python -m pytest -ra
```

Runs all unit tests and offline HTTP tests (about 2 seconds). PostGIS-marked tests report `SKIPPED` — a skipped test is **not** a success.

### 3.2 Smoke profile (delivery gate)

```bash
python -m unittest tests.test_delivery_smoke tests.test_task6_regressions tests.test_prediction_service -v
```

### 3.3 Strict PostGIS profile

```bash
cp .env.test.example .env.test            # first time only; DATABASE_URL must name spatial_test_db
python scripts/prepare_test_db.py --create
python -m pytest --require-postgis --require-rasters -ra
```

This runs `tests/test_integration_postgis.py`, which seeds the independent `T12 %` fixture layers (hospitals/parks/streets) before the module starts and deletes them afterwards. Assertions are expressed relative to the fixture constants in `tests/fixtures/loader.py`, so other data in the test database cannot break them.

### 3.4 Legacy contract diagnostics (optional)

```bash
python -m pytest -m legacy_contract --require-postgis -ra
```

Historical Mock-era expectations, kept for gap analysis only.

## 4. Coverage

`requirements-dev.txt` installs `pytest-cov`.

```bash
# Offline profile (what CI can run without a database)
python -m pytest --cov=backend --cov-report=term-missing \
  --cov-report=xml:docs/testing/coverage/coverage.xml \
  --cov-report=html:docs/testing/coverage/html

# Strict profile on a machine with spatial_test_db configured
python -m pytest --require-postgis --require-rasters \
  --cov=backend --cov-report=term-missing
```

Artifacts of the latest offline run: [coverage summary](coverage/coverage_summary.md), [XML](coverage/coverage.xml), [HTML](coverage/html/index.html).

Interpretation: modules whose code paths all live behind the database gate (routers/services for features, layers, spatial, NDVI/LST/landcover, imports) stay partially uncovered in the offline profile by design; they are exercised by the strict PostGIS profile and the existing `test_api.py` suite on a configured test database.

## 5. Fixture data

`tests/fixtures/data/layers.json` contains deterministic Tehran-based data with a `T12 ` name prefix:

| Layer | Geometry | Features | Key invariants |
|---|---|---|---|
| `T12 Hospitals` | Point | 12 | 8 inside the central bbox, 4 outside; fclass: 5 hospital, 4 clinic, 3 pharmacy |
| `T12 Parks` | Polygon | 2 | Park A has one redundant vertex that `simplify_tolerance=0.02` removes |
| `T12 Streets` | LineString | 2 | one line inside the central bbox, one outside |

All layers share `source_date = 2021-09-14` for date-filter tests. The seeder is idempotent (`DELETE ... name LIKE 'T12 %'` first; features cascade) and cleans up after the module finishes.

## 6. Sample requests

[HTTP file](samples/sample_requests.http) (VS Code REST Client / JetBrains) and [markdown](samples/sample_requests.md) with curl equivalents cover the main endpoints plus the documented error cases (400/404/422/500).

## 7. Conventions for new tests

1. Unit tests must not need the app or the database; put HTTP-level checks in a client-based test and DB checks under `@pytest.mark.postgis`.
2. Use the offline `offline_client` fixture for parameter-validation tests; assert the exact error `code` of the envelope, not only the status.
3. Never let tests read the developer's `.env`; the conftest enforces `spatial_test_db` for anything that connects.
4. Log-related assertions must go through a handler on `spatial.request` (the logger does not propagate).
5. New defect findings belong in `docs/testing/Issues_Log.md` with a strict-xfail pair (`known_issue`) instead of a commented-out test.
