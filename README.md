# Spatial-API-Backend
# Spatial API Backend

## Project Overview

FastAPI backend for Tehran spatial data and GeoAI results, using PostgreSQL/PostGIS for vector data and GeoTIFF files for raster analysis.

## Research Questions

- How can a spatial API expose consistent Tehran vector and raster queries?
- How can a client reproduce a spatial result, inspect its provenance and integrate published GeoAI outputs?

## Study Area

Tehran, Iran; API prediction requests use an approximate study bounding box (51.05–51.75°E, 35.50–35.90°N). This is not an authoritative administrative boundary.

## Reproduction Instructions

### Start locally

Use a Python environment supported by the geospatial dependencies (the original project used Python 3.14). From the repository root:

```bash
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Copy `.env.example` to `.env` and set your PostgreSQL connection. Create the database first, enable PostGIS and apply the migration with a database administrator or owner:

```sql
CREATE EXTENSION IF NOT EXISTS postgis;
```

```bash
psql -d spatial_db -f backend/db/migrations/001_create_spatial_tables.sql
psql -d spatial_db -f backend/db/migrations/002_performance_indexes.sql
python run.py
```

The API listens on http://127.0.0.1:8000. Launch from the repository root because raster paths are relative to it.

- Swagger: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc
- OpenAPI: http://127.0.0.1:8000/openapi.json
- Health: http://127.0.0.1:8000/api/v1/health

## API coverage (current implementation)

All routes below are under `/api/v1`. The generated OpenAPI schema is the authoritative list of deployed routes; revised contract documents also contain proposed capabilities.

| Area | Methods and paths |
|---|---|
| Health | GET /health, /ready |
| Layers | GET, POST /layers; GET, DELETE /layers/{layer_id} |
| Features | GET, POST /layers/{layer_id}/features; GET, PUT, DELETE /layers/{layer_id}/features/{feature_id} |
| Spatial | GET /spatial/nearby, /nearest, /distance; POST /spatial/within, /intersects, /buffer |
| Neighborhoods | GET /neighborhoods, /neighborhoods/{neighborhood_id} |
| Services | GET /services, /services/{service_id} |
| Rasters | GET /rasters/{filename}/metadata, /download |
| Raster analysis | GET /ndvi/at-point, /ndvi/statistics, /lst/at-point, /lst/statistics, /landcover/at-point, /landcover/statistics |
| Context | GET /context |
| GeoAI | GET /models; POST /predict |

Feature queries support bbox, category, class, date, limit, offset and optional simplify_tolerance. Vector geometries use WGS84 longitude/latitude. API response envelopes may contain a GeoJSON FeatureCollection within `data`; extract that object for GIS clients expecting bare GeoJSON.

## Data Sources & Licenses

Real datasets are not included in the repository. Place authorized processed rasters in `data/processed/raster/`:
- `tehran_ndvi_2021-09-14.tif`
- `tehran_lst_2021-09-13.tif`
- `tehran_landcover_2021.tif`

The import services in `backend/services/` cover neighborhood and service data. See [data resources](docs/data/Data_Resources_Report.md) and [data schema](docs/data/Data_Schema_Report.md) before importing. Do not commit credentials, private datasets or real `.env` files.

## Method/Workflow

1. Obtain original datasets from the candidate portals in the [data report](docs/data/Data_Resources_Report.md), verify licenses and record acquisition and processing details in [metadata](metadata/README.md).
2. Prepare validated WGS84 GeoJSON vectors and aligned rasters; for NDVI use `python scripts/compute_ndvi.py RED NIR MASK OUTPUT --scale PRODUCT_SCALE --offset PRODUCT_OFFSET` in a GDAL/NumPy environment. Specify actual product scaling and a mask where one means clear.
3. Run `python scripts/qa_datasets.py` in that environment; the strict gate fails on absent inputs. Import vectors using the existing services after confirming exact source metadata.
4. Start the API and PostGIS, run the [example notebook](notebooks/GeoAI_Spatial_API_Client.ipynb).
5. Publish approved model outputs using the [prediction catalog contract](docs/api/Prediction_Endpoint.md). Synthetic demo is opt-in.

### Docker

See [Docker guide](docs/deployment/Docker_Guide.md) for repeatable API/PostGIS deployment.

## Results

Run the independent validation smoke tests:

```bash
python -m unittest tests.test_delivery_smoke tests.test_task6_regressions tests.test_prediction_service -v
```

### Current pytest suite

Install dependencies and run the current tests:

```bash
python -m pip install -r requirements.txt -r requirements-dev.txt
python -m pytest -ra
```

Task 12 (testing) adds `tests/test_validation_unit.py`, `tests/test_services_unit.py`, `tests/test_middleware_request_id.py`, `tests/test_simplification_limit.py` (all offline), `tests/test_integration_postgis.py` plus the independent fixture set in `tests/fixtures/` for the strict profile. See the [testing guide](docs/testing/Testing_Guide.md) for all profiles, sample requests and the [coverage summary](docs/testing/coverage/coverage_summary.md). For coverage of the offline profile:

```bash
python -m pytest --cov=backend --cov-report=term-missing
```

By default, the historical Mock-era tests are **deselected**, not counted as passes. Current PostGIS integration tests skip if no dedicated test configuration exists; raster tests requiring absent files also skip. A skipped integration test is not evidence that PostGIS works.

For a strict verification on Windows PowerShell, with PostgreSQL running:

```powershell
# Only create the config if it is absent; never replace an existing one.
if (-not (Test-Path .env.test)) { Copy-Item .env.test.example .env.test }
notepad .env.test
# Set the test connection string and keep its database name spatial_test_db.
python scripts/prepare_test_db.py --create
python -m pytest --require-postgis --require-rasters -ra
```

The account used for setup needs CREATE DATABASE and PostGIS privileges, or an administrator can create the dedicated database and enable PostGIS first; then use `python scripts/prepare_test_db.py` without `--create`. The setup script only applies migrations to `spatial_test_db`; do not commit `.env.test`. Integration tests explicitly override application settings and start/stop the FastAPI lifespan. No tests should connect to the normal `.env` database.

The strict command expects the three authorized rasters listed above at their documented paths. Exact real-data statistics require the original datasets. To exercise synthetic raster statistics independently without changing those files, use a disposable checkout or the GitHub Actions workflow; set `TASK6_SYNTHETIC_RASTERS=1` only with fixtures from `scripts/generate_test_rasters.py`. Synthetic results are not validation of Tehran's real rasters.

### Historical contract gap analysis

The Mock-era test matrix and reports remain available; their IDs, expected responses and strict xfail markers have not been rewritten. Run them explicitly to measure outstanding compatibility gaps against the current PostGIS backend:

```bash
python -m pytest -m legacy_contract --require-postgis -ra
```

These tests contain obsolete mock IDs (e.g. `l_01`, `f_1001`) and historical contract expectations. Failures and unexpected passes in this diagnostic run require review; they are not counted as current-suite successes.

## Documentation

- [Project overview](docs/project/project_overview.md)
- [Delivery and task plan](docs/project/task_plan.md)
- [API documentation](docs/api/API_Documentation.md)
- [Revised API contract](docs/api/API_Contract_Revised.md)
- [Validation specification](docs/api/Validation_Specification_Revised.md)
- [Validation reports](docs/testing/README.md)
- [QGIS requirements](docs/spatial/Visualization_Requirements.md)

## Maps & Figures

- [Architecture diagram](docs/architecture/README.md)
- [Portable QGIS project](qgis/README.md) and [synthetic overview map](maps/step08_synthetic_overview.png)
- [Synthetic QA report](metadata/qa_demo.json)

## Limitations

No authorized real model outputs or real rasters/vectors were available for this delivery. The included QGIS map and prediction examples are explicitly synthetic and must not be used as evidence of actual Tehran conditions. Task 10 is conditional: there is no file upload endpoint. The API is a local development service; for untrusted deployment add authentication, TLS and rate controls. Real-data validation and source-license verification remain pending. The repository owner has not designated a code license; do not assume public redistribution rights.

## Data Availability

Only fictional test material is checked in. Real data must be separately acquired, verified and placed at the manifest paths. Do not commit raw/private datasets or credentials.

## References

- [Data resource research](docs/data/Data_Resources_Report.md)
- [API prediction contract](docs/api/Prediction_Endpoint.md)
- [Step 08 completion checklist](docs/project/Step_08_Completion.md)
