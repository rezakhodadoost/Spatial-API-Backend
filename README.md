# Spatial API Backend

FastAPI backend for Tehran spatial data and GeoAI results, using PostgreSQL/PostGIS for vector data and GeoTIFF files for raster analysis.

## Start locally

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

Feature queries support bbox, category, class, date, limit, offset and optional simplify_tolerance. Vector geometries use WGS84 longitude/latitude. API response envelopes may contain a GeoJSON FeatureCollection within `data`; extract that object for GIS clients expecting bare GeoJSON.

## Data

Real datasets are not included in the repository. Place authorized processed rasters in `data/processed/raster/`:
- `tehran_ndvi_2021-09-14.tif`
- `tehran_lst_2021-09-13.tif`
- `tehran_landcover_2021.tif`

The import services in `backend/services/` cover neighborhood and service data. See [data resources](docs/data/Data_Resources_Report.md) and [data schema](docs/data/Data_Schema_Report.md) before importing. Do not commit credentials, private datasets or real `.env` files.

## Docker

See [Docker guide](docs/deployment/Docker_Guide.md) for repeatable API/PostGIS deployment.

## Verification

Run the independent validation smoke tests:

```bash
python -m unittest tests.test_delivery_smoke tests.test_task6_regressions -v
```

For PostGIS integration, create a separate `spatial_test_db`, apply the same migration and use `.env.test.example` as a template. Install development dependencies, place the expected raster inputs, then run:

```bash
python -m pip install -r requirements-dev.txt
python -m pytest tests/test_api.py -q
```

The existing Mock-era contract tests and reports are historical evidence, not proof of the current PostGIS build. Review their known mismatches before using the entire pytest suite as a release gate.

## Documentation

- [Project overview](docs/project/project_overview.md)
- [Delivery and task plan](docs/project/task_plan.md)
- [API documentation](docs/api/API_Documentation.md)
- [Revised API contract](docs/api/API_Contract_Revised.md)
- [Validation specification](docs/api/Validation_Specification_Revised.md)
- [Validation reports](docs/testing/README.md)
- [QGIS requirements](docs/spatial/Visualization_Requirements.md)

The prediction/model endpoints proposed in the contract are not implemented on this baseline. See the delivery plan for open acceptance items.
