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
|---|---|---|
| GET | `/layers/{layer_id}/features` | List features (`bbox`, `category`, `limit`, `offset`) |
| GET | `/layers/{layer_id}/features/{feature_id}` | Get a feature |
| POST | `/layers/{layer_id}/features` | Create a feature |
| PUT | `/layers/{layer_id}/features/{feature_id}` | Update a feature |
| DELETE | `/layers/{layer_id}/features/{feature_id}` | Delete a feature |

### Spatial (generic)

`GET /spatial/nearby`, `GET /spatial/nearest`, `POST /spatial/within`, `POST /spatial/intersects`,
`GET /spatial/distance`, `POST /spatial/buffer` — see `docs/api/API_Documentation.md`.

### Tehran Spatial Context (Task 3)

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | API status + database status (`ok` / `not_configured` / `unavailable`) |
| GET | `/neighborhoods` | Neighborhoods as GeoJSON FeatureCollection (`bbox`, `q`, `limit`, `offset`, `include_geometry`, `crs`) |
| GET | `/neighborhoods/{neighborhood_id}` | One neighborhood |
| GET | `/services` | Urban services (`bbox`, `category`, `neighborhood_id`, `q`, `limit`, `offset`, `crs`) |
| GET | `/landcover` | Land cover (`bbox`, `class`, `date` or `start_date`+`end_date`, `limit`, `offset`, `crs`) |
| GET | `/context?lat=&lon=` | Neighborhood, land cover and NDVI/LST summary for a point (optional `date`) |

Details, error codes and examples: `docs/api/API_Documentation.md` (section 11).

## Validation Reports and Evidence

The existing [testing documentation, screenshots, and response samples](docs/testing/README.md) are indexed in one place.

## Running the Tests

```bash
python -m pytest -q
```

Tests of the Task 3 endpoints use a fake repository (`tests/conftest.py`), so no database is needed.
The fake data lives only inside the tests and is never served by the real API.

## Database Layer

`backend/db/repository.py` defines the contract (`SpatialRepository`) between the HTTP layer and the
PostGIS layer. Until a real implementation is wired in `backend/db/dependencies.py`, `/health` reports
`database: "not_configured"` and the data endpoints return a controlled `503 SERVICE_UNAVAILABLE`.

## Configuration

| Variable | Default | Description |
|---|---|---|
| `STUDY_AREA_BBOX` | `51.05,35.50,51.75,35.90` | `minLon,minLat,maxLon,maxLat` of the study area (Tehran) used to validate coordinates |

Never commit credentials or a real `.env` file (`.env` is in `.gitignore`).
