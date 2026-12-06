# Spatial API Backend

A RESTful backend API built with **FastAPI** for managing spatial data and providing basic spatial operations.

> **Project Status:** Initial Stub Version (v1.0.0)  
> The current implementation uses mock data. Database integration and real spatial data processing are not configured yet.

## Features

- Health check endpoint
- Layer management (Create, Read, Delete)
- Feature management (Create, Read, Update, Delete)
- Spatial query endpoints
- GeoJSON-based data models
- Input validation using Pydantic
- Standardized API error responses
- Automated API tests using Pytest

## Tech Stack

- Python 3.14.7
- FastAPI 0.165.0
- Pydantic 2.14.4
- Uvicorn 0.54.0
- Pytest 9.2.0

## Project Structure

```text
spatial-api-backend/
│
├── backend/
│   ├── db/
│   ├── routers/
│   │   ├── health.py
│   │   ├── layers.py
│   │   ├── features.py
│   │   └── spatial.py
│   │
│   ├── schemas/
│   │   └── models.py
│   │
│   ├── services/
│   │   ├── mock_data.py
│   │   ├── layer_service.py
│   │   ├── feature_service.py
│   │   └── spatial_service.py
│   │
│   ├── exception_handlers.py
│   └── main.py
│
├── config/
├── docs/
├── tests/
│   └── test_api.py
│
├── README.md
└── .gitignore
```

## Installation

Clone the repository:

```bash
git clone <repository-url>
cd spatial-api-backend
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate the virtual environment on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
python -m pip install fastapi uvicorn pytest httpx
```

## Running the Application

Start the development server:

```bash
uvicorn backend.main:app --reload
```

The API will be available at:

```text
http://127.0.0.1:8000
```

### API Documentation

FastAPI automatically generates interactive API documentation.

- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc
- OpenAPI Schema: http://127.0.0.1:8000/openapi.json

## API Endpoints

Base URL:

```text
/api/v1
```

### Health

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Check API status |

### Layers

| Method | Endpoint | Description |
|---|---|---|
| GET | `/layers` | List layers |
| POST | `/layers` | Create a layer |
| GET | `/layers/{layer_id}` | Get a layer |
| DELETE | `/layers/{layer_id}` | Delete a layer |

### Features

| Method | Endpoint | Description |
|---



---

## Database & Spatial Layer (Task 3)

The API reads neighborhoods, services and land cover from **PostgreSQL + PostGIS**.

### Configuration

```bash
cp .env.example .env        # then edit .env with your own local values
```

`.env` is git-ignored. Never commit or share real credentials. Connection is
configured with `DATABASE_URL` or `DB_HOST/DB_PORT/DB_NAME/DB_USER/DB_PASSWORD`;
pool size and timeouts are set in `.env.example`.

### Code layout

| Path | Purpose |
|---|---|
| `config/settings.py` | Environment-based settings (validated) |
| `backend/db/connection.py` | Connection pool, `get_connection()`, `check_database()` |
| `backend/db/exceptions.py` | Safe, generic DB exceptions |
| `backend/repositories/` | Parameterized read-only queries (neighborhoods, services, landcover, context) |
| `sql/` | Reference schema + **synthetic** test fixtures |
| `scripts/inspect_db.py` | Read-only report of the real DB structure/quality |
| `scripts/init_test_db.py` | Load schema + fixtures into a throwaway test DB |
| `docs/db/Database_Spatial_Report.md` | Spatial rules, SRID handling, NDVI/LST status, limitations |

### Running the database tests

```bash
# Use a THROWAWAY database with PostGIS, never the real one:
export TEST_DATABASE_URL=postgresql://user:password@localhost:5432/spatial_test
python -m pytest tests/test_db_layer.py -v
```

Without `TEST_DATABASE_URL` the integration tests are skipped and only the unit tests run.

---

## Land cover, NDVI and LST (Task 4)

New endpoints (details and real sample responses: `docs/spatial/Task4_Landcover_NDVI_LST.md`, `docs/spatial/Task4_Examples.md`):

| Endpoint | Purpose |
|---|---|
| `GET /api/v1/landcover?lat=&lon=` | Class of the raster pixel at a point |
| `GET /api/v1/landcover?bbox=&class=&date=&limit=&offset=` | GeoJSON `FeatureCollection` of land-cover polygons |
| `GET /api/v1/landcover/classes` | Classification table |
| `GET /api/v1/ndvi` / `GET /api/v1/lst` | Point value or bbox statistics (LST in degrees Celsius) |

* `bbox` order is **`maxLat,maxLon,minLat,minLon`** (EPSG:4326 degrees).
* GeoJSON coordinates are `[longitude, latitude]` (EPSG:4326).
* Dates: `date=YYYY-MM-DD` or `date_from` / `date_to` (inclusive).
* If a raster table or data is missing, the response says so (`status: no_data_source | out_of_coverage | nodata | ...`); no values are ever invented.

```bash
curl "http://localhost:8000/api/v1/landcover?lat=35.65&lon=51.32"
curl "http://localhost:8000/api/v1/landcover?bbox=35.70,51.40,35.60,51.30&class=10&limit=50"
curl "http://localhost:8000/api/v1/ndvi?bbox=35.70,51.40,35.60,51.30&date_from=2025-06-01&date_to=2025-06-30"
```

Try it with synthetic fixtures on a throwaway database:

```bash
export TEST_DATABASE_URL=postgresql://user:password@localhost:5432/spatial_test
python -m scripts.init_test_db --with-raster
python -m pytest tests -v
```
