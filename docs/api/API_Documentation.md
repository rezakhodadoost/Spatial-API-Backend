# Spatial API Backend — API Documentation

**API Version:** 1.0.0  
**Base URL:** `/api/v1`  
**Status:** Development / Mock Data

## 1. Overview

The Spatial API Backend provides RESTful endpoints for managing spatial layers, GeoJSON features, and performing spatial operations.

The API currently uses mock data for development and testing. Spatial operations are not yet connected to a real spatial database.

## 2. Coordinate Reference System

- Coordinate Reference System: WGS84
- SRID: EPSG:4326
- Coordinate order: `[longitude, latitude]`
- Longitude range: -180 to 180
- Latitude range: -90 to 90
- Distance units: meters
- Area units: square meters

## 3. Response Format

### Success Response

```json
{
  "success": true,
  "data": {},
  "meta": {
    "count": 1,
    "total": 1,
    "limit": 20,
    "offset": 0
  }
}
```

The `meta` object is optional. It is used for pagination and result information.

### Error Response

```json
{
  "success": false,
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Request parameters are invalid.",
    "details": [
      {
        "field": "lat",
        "issue": "Input should be less than or equal to 90."
      }
    ]
  }
}
```

## 4. Health Endpoint

### GET `/health`

Checks whether the API service is responding.

**Response fields:**

| Field | Type | Description |
|---|---|---|
| status | string | API status |
| database | string | Database configuration status |
| version | string | API version |
| timestamp | string | UTC timestamp |

**Example response:**

```json
{
  "success": true,
  "data": {
    "status": "ok",
    "database": "not_configured",
    "version": "1.0.0",
    "timestamp": "2026-11-21T08:00:00+00:00"
  }
}
```

## 5. Layer Endpoints

### 5.1 List Layers

**GET** `/layers`

Returns available layers.

**Query Parameters:**

| Parameter | Type | Default | Constraints |
|---|---|---|---|
| limit | integer | 20 | 1–100 |
| offset | integer | 0 | Minimum 0 |
| geometry_type | string | None | Point, LineString, Polygon, Mixed |

**Response:** `200 OK`

Returns a list of layers with pagination metadata.

### 5.2 Get Layer

**GET** `/layers/{layer_id}`

Returns details of a specific layer.

**Path Parameters:**

- `layer_id`: Layer identifier.

**Response:** `200 OK`

**Error:** `404 NOT_FOUND` if the layer does not exist.

### 5.3 Create Layer

**POST** `/layers`

Creates a new layer.

**Request Body:**

```json
{
  "name": "Tehran Buildings",
  "description": "Building footprints in Tehran",
  "geometry_type": "Polygon",
  "srid": 4326
}
```

**Fields:**

| Field | Type | Required | Constraints |
|---|---|---|---|
| name | string | Yes | 1–100 characters |
| description | string | No | Maximum 500 characters |
| geometry_type | string | Yes | Point, LineString, Polygon, Mixed |
| srid | integer | No | Must be 4326; default 4326 |

**Response:** `201 Created`

**Possible errors:** `409 CONFLICT`, `400 BAD_REQUEST`, `422 VALIDATION_ERROR`.

*Note: The current mock service returns a sample layer and does not persist it.*

### 5.4 Delete Layer

**DELETE** `/layers/{layer_id}`

Deletes a layer.

**Response:** `200 OK`

```json
{
  "success": true,
  "data": {
    "id": "layer_001",
    "deleted": true,
    "deleted_features": 10
  }
}
```

**Error:** `404 NOT_FOUND`.

## 6. Feature Endpoints

All feature endpoints use the following base path:

`/layers/{layer_id}/features`

### 6.1 List Features

**GET** `/layers/{layer_id}/features`

Returns features belonging to a layer as a GeoJSON FeatureCollection.

**Query Parameters:**

| Parameter | Type | Default | Description |
|---|---|---|---|
| bbox | string | None | Bounding box: minLng,minLat,maxLng,maxLat; valid WGS84 coordinates |
| category | string | None | Filter by feature category (`properties.category`) |
| class | string | None | Filter by feature class (`properties.fclass`) |
| date | date | None | Filter by layer source date (`YYYY-MM-DD`) |
| limit | integer | 100 | 1-1000 |
| offset | integer | 0 | Minimum 0 |

**Example:**

`GET /layers/1/features?bbox=51.3,35.6,51.5,35.8&class=road&date=2021-09-14&limit=100&offset=0`

**Response:** `200 OK`

Returns a GeoJSON FeatureCollection with pagination metadata (`count`, `total`, `limit`, `offset`).

**Possible errors:**

- `400 INVALID_BBOX`: Invalid bounding box values or coordinate ranges.
- `404 NOT_FOUND`: The requested layer does not exist.
- `422 VALIDATION_ERROR`: Invalid query parameter values, including date, limit, or offset.
- `503 DATABASE_UNAVAILABLE`: Database service is unavailable.

### 6.2 Get Feature

**GET** `/layers/{layer_id}/features/{feature_id}`

Returns one feature.

**Response:** `200 OK`

**Error:** `404 NOT_FOUND`.

### 6.3 Create Feature

**POST** `/layers/{layer_id}/features`

Creates a feature in a layer.

**Request Body:**

```json
{
  "type": "Feature",
  "geometry": {
    "type": "Point",
    "coordinates": [51.389, 35.6892]
  },
  "properties": {
    "name": "Tehran",
    "category": "City"
  }
}
```

**Validation Rules:**

- `type` must be `Feature`.
- Geometry is required.
- Coordinates must be within valid longitude and latitude ranges.
- Polygon rings must be closed and contain at least four positions.
- LineString must contain at least two positions.
- Properties are optional.
- Properties size must not exceed 10 KB.
- `properties.name` must not exceed 200 characters.
- `properties.category` must not exceed 50 characters.

**Response:** `201 Created`

**Error:** `404 NOT_FOUND`, `422 VALIDATION_ERROR`.

### 6.4 Update Feature

**PUT** `/layers/{layer_id}/features/{feature_id}`

Updates an existing feature.

**Request Body:**

```json
{
  "properties": {
    "name": "Updated Tehran",
    "category": "Capital"
  }
}
```

**Rules:**

- At least one of `geometry` or `properties` must be provided.
- Neither field may be explicitly null.
- The current schema accepts geometry and properties as optional fields.

**Response:** `200 OK`

**Error:** `404 NOT_FOUND`, `422 VALIDATION_ERROR`.

### 6.5 Delete Feature

**DELETE** `/layers/{layer_id}/features/{feature_id}`

Deletes a feature.

**Response:** `200 OK`

```json
{
  "success": true,
  "data": {
    "id": "feature_001",
    "deleted": true
  }
}
```

**Error:** `404 NOT_FOUND`.

## 7. Spatial Endpoints

### 7.1 Nearby

**GET** `/spatial/nearby`

Finds features near a given coordinate.

**Query Parameters:**

| Parameter | Type | Required | Default | Constraints |
|---|---|---|---|---|
| lat | float | Yes | — | -90 to 90 |
| lng | float | Yes | — | -180 to 180 |
| radius | float | Yes | — | Greater than 0, maximum 50000 meters |
| layer_id | string | No | None | Layer identifier |
| category | string | No | None | Feature category |
| limit | integer | No | 50 | 1–500 |
| offset | integer | No | 0 | Minimum 0 |

**Example:**

`GET /spatial/nearby?lat=35.6892&lng=51.389&radius=1000`

**Response:** `200 OK`

Returns a FeatureCollection.

**Error:** `404 NOT_FOUND`.

### 7.2 Nearest

**GET** `/spatial/nearest`

Finds the nearest features to a coordinate.

**Query Parameters:**

| Parameter | Type | Required | Default | Constraints |
|---|---|---|---|---|
| lat | float | Yes | — | -90 to 90 |
| lng | float | Yes | — | -180 to 180 |
| layer_id | string | No | None | Layer identifier |
| k | integer | No | 1 | 1–50 |

**Response:** `200 OK`

Returns a FeatureCollection.

**Error:** `404 NOT_FOUND`.

### 7.3 Within

**POST** `/spatial/within`

Finds features located within a supplied geometry.

**Request Body:**

```json
{
  "geometry": {
    "type": "Polygon",
    "coordinates": [
      [
        [51.3, 35.6],
        [51.5, 35.6],
        [51.5, 35.8],
        [51.3, 35.8],
        [51.3, 35.6]
      ]
    ]
  },
  "layer_id": "layer_001",
  "limit": 100,
  "offset": 0
}
```

**Fields:**

| Field | Type | Required | Default | Constraints |
|---|---|---|---|---|
| geometry | Geometry | Yes | — | Valid GeoJSON geometry |
| layer_id | string | No | None | Layer identifier |
| limit | integer | No | 100 | 1–1000 |
| offset | integer | No | 0 | Minimum 0 |

**Response:** `200 OK`

Returns a FeatureCollection.

**Possible errors:** `400 BAD_REQUEST`, `404 NOT_FOUND`, `413 PAYLOAD_TOO_LARGE`, `422 VALIDATION_ERROR`.

### 7.4 Intersects

**POST** `/spatial/intersects`

Finds features intersecting the supplied geometry.

**Request Body:**

Uses the same structure as the Within endpoint.

**Response:** `200 OK`

Returns a FeatureCollection.

**Possible errors:** `404 NOT_FOUND`, `422 VALIDATION_ERROR`.

### 7.5 Distance

**GET** `/spatial/distance`

Calculates the distance between two geographic coordinates.

**Query Parameters:**

| Parameter | Type | Required | Constraints |
|---|---|---|---|
| from_lat | float | Yes | -90 to 90 |
| from_lng | float | Yes | -180 to 180 |
| to_lat | float | Yes | -90 to 90 |
| to_lng | float | Yes | -180 to 180 |

**Example:**

`GET /spatial/distance?from_lat=35.6892&from_lng=51.389&to_lat=35.7&to_lng=51.4`

**Response:** `200 OK`

```json
{
  "success": true,
  "data": {
    "distance_m": 1234.5,
    "distance_km": 1.235,
    "method": "geography"
  }
}
```

**Note:** The current mock implementation returns a fixed sample distance. It does not calculate the distance from the submitted coordinates.

### 7.6 Buffer

**POST** `/spatial/buffer`

Creates a buffer around a supplied geometry.

**Request Body:**

```json
{
  "geometry": {
    "type": "Point",
    "coordinates": [51.389, 35.6892]
  },
  "distance": 500,
  "segments": 8
}
```

**Fields:**

| Field | Type | Required | Default | Constraints |
|---|---|---|---|---|
| geometry | Geometry | Yes | — | Valid GeoJSON geometry |
| distance | float | Yes | — | Greater than 0, maximum 100000 meters |
| segments | integer | No | 8 | 4–64 |

**Response:** `200 OK`

Returns a GeoJSON Feature containing a Polygon and buffer properties:

- `distance_m`: Buffer distance in meters.
- `area_m2`: Buffer area in square meters.

**Possible errors:** `400 BAD_REQUEST`, `404 NOT_FOUND`, `422 VALIDATION_ERROR`.

**Note:** The current mock implementation returns a predefined polygon and sample area. It does not perform a real buffer calculation.

## 8. Common Error Codes

| HTTP Status | Error Code | Description |
|---|---|---|
| 400 | BAD_REQUEST / INVALID_BBOX | Invalid request or bounding box |
| 404 | NOT_FOUND | Requested resource does not exist |
| 405 | METHOD_NOT_ALLOWED | HTTP method is not supported |
| 409 | CONFLICT | Resource conflict |
| 413 | PAYLOAD_TOO_LARGE | Request payload exceeds allowed size |
| 415 | UNSUPPORTED_MEDIA_TYPE | Unsupported content type |
| 422 | VALIDATION_ERROR | Request validation failed |
| 500 | INTERNAL_ERROR | Unexpected server error |
| 503 | SERVICE_UNAVAILABLE | Service or required dependency unavailable |

Not all error codes in this table are currently implemented by the backend.

## 9. Pagination

Paginated endpoints use:

- `limit`: Maximum number of results.
- `offset`: Number of results to skip.
- `count`: Number of results returned in the current page.
- `total`: Total number of matching results before pagination.

## 10. Current Implementation Limitations

The current backend is a development stub.

- Data is stored in mock Python objects.
- Database persistence is not implemented.
- Creating and updating resources do not persist changes.
- Deleting resources does not modify stored mock data.
- Spatial queries do not perform real geometric calculations.
- Distance returns a fixed sample value.
- Buffer returns a predefined polygon.
- Authentication and authorization are not implemented.

These limitations must be addressed before production deployment.