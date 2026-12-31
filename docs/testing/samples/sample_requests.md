# Sample requests (Task 12)

Ready-to-send samples live in [`sample_requests.http`](sample_requests.http) (VS Code REST Client / JetBrains HTTP client). The curl equivalents for the most important cases are below; start the API with `python run.py` and the base URL is `http://127.0.0.1:8000`.

## Happy path

```bash
# Health and readiness
curl -s http://127.0.0.1:8000/api/v1/health
curl -s http://127.0.0.1:8000/api/v1/ready

# Feature list with bbox, category, pagination and simplification
curl -s "http://127.0.0.1:8000/api/v1/layers/1/features?bbox=51.30,35.62,51.40,35.72&category=hospital&limit=5&offset=0&simplify_tolerance=0.01"

# Request-ID echo (useful when correlating with server logs)
curl -s -H "X-Request-ID: manual-test-001" \
  "http://127.0.0.1:8000/api/v1/layers/1/features?limit=3"

# Nearby, sorted by distance
curl -s "http://127.0.0.1:8000/api/v1/spatial/nearby?lat=35.70&lng=51.40&radius=2000"
```

## Documented error cases

| Case | Request | Expected |
|---|---|---|
| 422 validation | `curl "…/api/v1/spatial/nearby?lat=abc&lng=51.4&radius=1"` | `VALIDATION_ERROR`, details field `lat` |
| 422 limit bound | `curl "…/api/v1/layers/1/features?limit=1001"` | `VALIDATION_ERROR` (max 1000) |
| 422 simplify bound | `curl "…/api/v1/layers/1/features?simplify_tolerance=0.02"` | `VALIDATION_ERROR` (max 0.01) |
| 400 bbox shape | `curl "…/api/v1/layers/1/features?bbox=1,2,3"` | `INVALID_BBOX` |
| 400 bbox range | `curl "…/api/v1/layers/1/features?bbox=181,0,182,1"` | `INVALID_BBOX` |
| 400 malformed JSON | `curl -X POST …/spatial/within -H 'Content-Type: application/json' -d '{bad'` | `BAD_REQUEST` |
| 404 resource | `curl "…/api/v1/layers/999999/features"` | `NOT_FOUND` |
| 404 route | `curl "…/api/v1/no/such/route"` | `NOT_FOUND` |
| 405 method | `curl -X DELETE …/api/v1/health` | `METHOD_NOT_ALLOWED` |

Every error response uses the standard envelope `{"success": false, "error": {"code", "message", "details"}}` and every response carries an `X-Request-ID` header.

## Raster and GeoAI (require `data/processed/raster` inputs)

```bash
curl -s "http://127.0.0.1:8000/api/v1/ndvi/statistics?bbox=51.3,35.6,51.4,35.7"
curl -s "http://127.0.0.1:8000/api/v1/models"
curl -s -X POST http://127.0.0.1:8000/api/v1/predict \
  -H 'Content-Type: application/json' \
  -d '{"lat": 35.70, "lon": 51.40, "task": "flood_risk"}'
```
