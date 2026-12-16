
import asyncio
import os
from pathlib import Path
from uuid import uuid4
import backend.services.context_service as context_service
import pytest
from dotenv import load_dotenv


# سازگاری psycopg با event loop در ویندوز
if os.name == "nt":
    asyncio.set_event_loop_policy(
        asyncio.WindowsSelectorEventLoopPolicy()
    )


# بارگذاری تنظیمات دیتابیس تست، قبل از import کردن برنامه
PROJECT_ROOT = Path(__file__).resolve().parents[1]
TEST_ENV_FILE = PROJECT_ROOT / ".env.test"

if not TEST_ENV_FILE.exists():
    raise RuntimeError(
        f".env.test was not found: {TEST_ENV_FILE}"
    )

load_dotenv(TEST_ENV_FILE, override=True)

database_url = os.getenv("DATABASE_URL", "")

if not database_url:
    raise RuntimeError(
        "DATABASE_URL is missing in .env.test"
    )

if "spatial_test_db" not in database_url:
    raise RuntimeError(
        "Tests must run against spatial_test_db. "
        "Check DATABASE_URL in .env.test"
    )


from fastapi.testclient import TestClient

from backend.main import app


client = TestClient(app)


def test_health():
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json()["success"] is True


def test_list_layers():
    response = client.get("/api/v1/layers")

    assert response.status_code == 200
    assert response.json()["success"] is True


def create_layer(client, name=None, geometry_type="Point"):
    if name is None:
        name = f"pytest_layer_{uuid4().hex[:12]}"

    assert response.status_code == 200
    assert response.json()["data"]["id"] == "l_01"


def test_get_unknown_layer():
    response = client.get("/api/v1/layers/unknown")

    assert response.status_code == 404
    assert response.json()["success"] is False


def test_create_layer():
    response = client.post(
        "/api/v1/layers",
        json={
            "name": name,
            "description": "Automated test layer",
            "geometry_type": geometry_type,
            "srid": 4326,
        },
    )

    assert response.status_code == 201
    assert response.json()["data"]["name"] == "Test Layer"

@pytest.fixture
def test_layer(client):
    """Create and automatically remove a temporary layer."""
    layer = create_layer(client)

    assert response.status_code == 200
    assert response.json()["data"]["type"] == "FeatureCollection"


def test_get_feature():
    response = client.get(
        "/api/v1/layers/l_01/features/f_1001"
    )

    assert response.status_code == 200
    assert response.json()["data"]["id"] == "f_1001"


def test_invalid_bbox():
    response = client.get(
        "/api/v1/layers/l_01/features?bbox=invalid"
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "INVALID_BBOX"


def test_nearby():
    response = client.get(
        "/api/v1/spatial/nearby",
        params={
            "lat": 35.6892,
            "lng": 51.389,
            "radius": 1000,
        },
    )

    assert response.status_code == 200
    assert response.json()["success"] is True


def test_nearest():
    response = client.get(
        "/api/v1/spatial/nearest",
        params={
            "lat": 35.6892,
            "lng": 51.389,
        },
    )

    assert response.status_code == 200


def test_distance():
    response = client.get(
        "/api/v1/spatial/distance",
        params={
            "from_lat": 35.6892,
            "from_lng": 51.389,
            "to_lat": 35.7,
            "to_lng": 51.4,
        },
    )

    assert response.status_code == 200
    assert response.json()["data"]["distance_m"] > 0


def test_buffer():
    response = client.post(
        "/api/v1/spatial/buffer",
        json={
            "geometry": {
                "type": "Point",
                "coordinates": [51.389, 35.6892],
            },
            "distance": 500,
        },
    )

    assert response.status_code == 200
    assert response.json()["data"]["type"] == "Feature"


def test_delete_layer():
    response = client.delete("/api/v1/layers/l_01")

    assert response.status_code == 200
    assert response.json()["data"]["deleted"] is True


def test_create_feature():
    response = client.post(
        "/api/v1/layers/l_01/features",
        json={
            "type": "Feature",
            "geometry": {
                "type": "Point",
                "coordinates": [51.389, 35.6892],
            },
            "properties": {"name": "Test"},
        },
    )

    assert response.status_code == 201
    assert response.json()["success"] is True


# ---------------------------------------------------------
# Health
# ---------------------------------------------------------


def test_health(client):
    response = client.get(f"{BASE_URL}/health")

    assert response.status_code == 200

    data = response_data(response)
    assert isinstance(data, dict)


# ---------------------------------------------------------
# Layers
# ---------------------------------------------------------


def test_create_layer(client):
    name = f"pytest_create_{uuid4().hex[:10]}"

    response = client.post(
        f"{BASE_URL}/layers",
        json={
            "name": name,
            "description": "Layer creation test",
            "geometry_type": "Point",
            "srid": 4326,
        },
    )

    assert response.status_code in (200, 201), response.text

    data = response_data(response)
    assert data["name"] == name
    assert data["geometry_type"] == "Point"

    layer_id = data["id"]

    # پاک‌سازی لایه‌ای که در این تست ساخته شد
    delete_response = client.delete(
        f"{BASE_URL}/layers/{layer_id}"
    )
    assert delete_response.status_code in (200, 204), (
        delete_response.text
    )


def test_list_layers(client):
    response = client.get(f"{BASE_URL}/layers")

    assert response.status_code == 200

    data = response_data(response)
    assert isinstance(data, (list, dict))


def test_get_layer(client, test_layer):
    layer_id = test_layer["id"]

    response = client.get(
        f"{BASE_URL}/layers/{layer_id}"
    )

    assert response.status_code == 200

    data = response_data(response)
    assert str(data["id"]) == str(layer_id)


def test_delete_layer(client):
    layer = create_layer(client)
    layer_id = layer["id"]

    response = client.delete(
        f"{BASE_URL}/layers/{layer_id}"
    )

    assert response.status_code in (200, 204), response.text

    get_response = client.get(
        f"{BASE_URL}/layers/{layer_id}"
    )

    assert get_response.status_code == 404


def test_create_layer_validation(client):
    response = client.post(
        f"{BASE_URL}/layers",
        json={
            "name": "",
            "description": "Invalid layer",
            "geometry_type": "InvalidGeometry",
            "srid": 4326,
        },
    )

    assert response.status_code == 422


# ---------------------------------------------------------
# Features
# ---------------------------------------------------------


def test_create_feature(client, test_layer):
    layer_id = test_layer["id"]

    feature = create_feature(client, layer_id)

    assert feature is not None
    assert "id" in feature


def test_list_features(client, test_layer):
    layer_id = test_layer["id"]

    create_feature(client, layer_id)

    response = client.get(
        f"{BASE_URL}/layers/{layer_id}/features"
    )

    assert response.status_code == 200

    data = response_data(response)
    assert isinstance(data, dict)
    assert data.get("type") == "FeatureCollection"
    assert isinstance(data.get("features"), list)
    assert len(data["features"]) >= 1


def test_get_feature(client, test_layer):
    layer_id = test_layer["id"]
    feature = create_feature(client, layer_id)
    feature_id = feature["id"]

    response = client.get(
        f"{BASE_URL}/layers/{layer_id}/features/{feature_id}"
    )

    assert response.status_code == 200

    data = response_data(response)
    assert str(data["id"]) == str(feature_id)


def test_update_feature(client, test_layer):
    layer_id = test_layer["id"]
    feature = create_feature(client, layer_id)
    feature_id = feature["id"]

    response = client.put(
        "/api/v1/layers/l_01/features/f_1001",
        json={"properties": {"name": "Updated"}},
    )

    assert response.status_code == 200
    assert response.json()["success"] is True


def test_delete_feature():
    response = client.delete(
        "/api/v1/layers/l_01/features/f_1001"
    )

    assert response.status_code == 200
    assert response.json()["data"]["deleted"] is True


def test_within():
    response = client.post(
        "/api/v1/spatial/within",
        json={
            "geometry": {
                "type": "Point",
                "coordinates": [51.389, 35.6892],
            }
        },
    )

    assert response.status_code == 200
    assert response.json()["data"]["type"] == "FeatureCollection"


def test_delete_feature(client, test_layer):
    layer_id = test_layer["id"]
    feature = create_feature(client, layer_id)
    feature_id = feature["id"]

    response = client.delete(
        f"{BASE_URL}/layers/{layer_id}/features/{feature_id}"
    )

    assert response.status_code in (200, 204), response.text

    get_response = client.get(
        f"{BASE_URL}/layers/{layer_id}/features/{feature_id}"
    )

    assert get_response.status_code == 404


# ---------------------------------------------------------
# Spatial operations
# ---------------------------------------------------------


def test_distance(client):
    response = client.get(
        f"{BASE_URL}/spatial/distance",
        params={
            "from_lat": 35.6892,
            "from_lng": 51.389,
            "to_lat": 35.7000,
            "to_lng": 51.4000,
        },
    )

    assert response.status_code == 200
    assert response.json()["data"]["type"] == "FeatureCollection"

def test_invalid_feature_coordinates():
    response = client.post(
        "/api/v1/layers/l_01/features",
        json={
            "type": "Feature",
            "geometry": {
                "type": "Point",
                "coordinates": [250, 35.6892],
            },
            "properties": {"name": "Invalid Point"},
        },
    )

    assert response.status_code == 422
    assert response.json()["success"] is False
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_nearby_invalid_radius():
    response = client.get(
        "/api/v1/spatial/nearby",
        params={
            "lat": 35.6892,
            "lng": 51.389,
            "radius": 0,
        },
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_nearest_invalid_k():
    response = client.get(
        "/api/v1/spatial/nearest",
        params={
            "lat": 35.6892,
            "lng": 51.389,
            "k": 0,
        },
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_buffer_invalid_distance():
    response = client.post(
        "/api/v1/spatial/buffer",
        json={
            "geometry": {
                "type": "Point",
                "coordinates": [51.389, 35.6892],
            },
            "distance": 0,
        },
    )

    assert response.status_code == 200, response.text

    data = response_data(response)
    assert data is not None


def test_within(client, test_layer):
    layer_id = test_layer["id"]
    create_feature(client, layer_id)

    response = client.post(
        f"{BASE_URL}/spatial/within",
        json={
            "geometry": {
                "type": "Polygon",
                "coordinates": [[
                    [51.38, 35.68],
                    [51.40, 35.68],
                    [51.40, 35.70],
                    [51.38, 35.70],
                    [51.38, 35.68],
                ]],
            },
            "layer_id": int(layer_id),
            "limit": 100,
            "offset": 0,
        },
    )

    assert response.status_code == 200, response.text


def test_intersects(client, test_layer):
    layer_id = test_layer["id"]
    create_feature(client, layer_id)

    response = client.post(
        f"{BASE_URL}/spatial/intersects",
        json={
            "geometry": {
                "type": "Polygon",
                "coordinates": [[
                    [51.38, 35.68],
                    [51.40, 35.68],
                    [51.40, 35.70],
                    [51.38, 35.70],
                    [51.38, 35.68],
                ]],
            },
            "layer_id": int(layer_id),
            "limit": 100,
            "offset": 0,
        },
    )

    assert response.status_code == 200, response.text


# ---------------------------------------------------------
# HTTP and validation errors
# ---------------------------------------------------------


def test_get_nonexistent_layer(client):
    response = client.get(
        f"{BASE_URL}/layers/999999999"
    )

    assert response.status_code == 404


def test_invalid_layer_id(client):
    response = client.get(
        f"{BASE_URL}/layers/invalid"
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_buffer_invalid_segments():
    response = client.post(
        "/api/v1/spatial/buffer",
        json={
            "geometry": {
                "type": "Point",
                "coordinates": [51.389, 35.6892],
            },
            "distance": 500,
            "segments": 2,
        },
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_update_feature_empty_body():
    response = client.put(
        "/api/v1/layers/l_01/features/f_1001",
        json={},
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"

def test_get_unknown_feature():
    response = client.get(
        "/api/v1/layers/l_01/features/unknown_feature"
    )

    assert response.status_code == 404
    assert response.json()["success"] is False
    assert response.json()["error"]["code"] == "NOT_FOUND"
def test_method_not_allowed():
    response = client.post("/api/v1/health")

    assert response.status_code == 405


# ---------------------------------------------------------
# NDVI
# ---------------------------------------------------------


def test_ndvi_statistics(client):
    response = client.get(f"{BASE_URL}/ndvi/statistics")

    assert response.status_code == 200, response.text

    data = response_data(response)

    assert data["date"] == "2021-09-14"
    assert data["crs"] == "EPSG:32639"
    assert data["resolution_m"] == 10.0

    assert data["total_pixels"] == 14120148
    assert data["valid_pixels"] == 6175744
    assert data["nodata_pixels"] == 7944404

    assert -1 <= data["minimum"] <= 1
    assert -1 <= data["maximum"] <= 1
    assert -1 <= data["mean"] <= 1

    assert (
        data["negative_pixels"]
        + data["zero_pixels"]
        + data["positive_pixels"]
        == data["valid_pixels"]
    )


def test_ndvi_at_valid_point(client):
    response = client.get(
        f"{BASE_URL}/ndvi/at-point",
        params={
            "lon": 51.389,
            "lat": 35.6892,
        },
    )

    assert response.status_code == 200, response.text

    data = response_data(response)

    assert data["status"] == "valid"
    assert data["ndvi"] is not None
    assert -1 <= data["ndvi"] <= 1
    assert data["date"] == "2021-09-14"


def test_ndvi_outside_raster(client):
    response = client.get(
        f"{BASE_URL}/ndvi/at-point",
        params={
            "lon": 52,
            "lat": 36,
        },
    )

    assert response.status_code == 400


def test_ndvi_invalid_coordinates(client):
    response = client.get(
        f"{BASE_URL}/ndvi/at-point",
        params={
            "lon": 200,
            "lat": 35,
        },
    )

    assert response.status_code == 422

# ---------------------------------------------------------
# LST
# ---------------------------------------------------------


def test_lst_statistics(client):
    response = client.get(f"{BASE_URL}/lst/statistics")

    assert response.status_code == 200, response.text

    data = response_data(response)

    assert data["date"] == "2021-09-13"
    assert data["crs"] == "EPSG:32639"
    assert data["unit"] == "Celsius"
    assert data["resolution_m"] == 30.0

    assert data["total_pixels"] == 1569429
    assert data["valid_pixels"] == 555495
    assert data["nodata_pixels"] == 1013934
    assert data["valid_percentage"] == 35.39

    assert data["minimum"] == 28.31
    assert data["maximum"] == 54.49
    assert data["mean"] == 40.51
    assert data["standard_deviation"] == 4.31


def test_lst_at_valid_point(client):
    response = client.get(
        f"{BASE_URL}/lst/at-point",
        params={
            "lon": 51.389,
            "lat": 35.6892,
        },
    )

    assert response.status_code == 200, response.text

    data = response_data(response)

    assert data["status"] == "valid"
    assert data["lst"] is not None
    assert 28 <= data["lst"] <= 55
    assert data["unit"] == "Celsius"
    assert data["date"] == "2021-09-13"


def test_lst_outside_raster(client):
    response = client.get(
        f"{BASE_URL}/lst/at-point",
        params={
            "lon": 52,
            "lat": 36,
        },
    )

    assert response.status_code == 400


def test_lst_invalid_coordinates(client):
    response = client.get(
        f"{BASE_URL}/lst/at-point",
        params={
            "lon": 200,
            "lat": 35,
        },
    )

    assert response.status_code == 422

@pytest.fixture
def context_test_data(client, monkeypatch):
    created_layers = []

    # Generate unique layer names for each test run.
    neighborhood_name = f"pytest_neighborhoods_{uuid4().hex[:10]}"
    services_name = f"pytest_services_{uuid4().hex[:10]}"

    # Tell context_service which layers to query during this test.
    monkeypatch.setattr(
        context_service,
        "NEIGHBORHOOD_LAYER_NAME",
        neighborhood_name,
    )
    monkeypatch.setattr(
        context_service,
        "SERVICES_LAYER_NAME",
        services_name,
    )

    try:
        neighborhood_layer = create_layer(
            client,
            name=neighborhood_name,
            geometry_type="Polygon",
        )
        created_layers.append(neighborhood_layer)

        services_layer = create_layer(
            client,
            name=services_name,
            geometry_type="Point",
        )
        created_layers.append(services_layer)

        # Create test neighborhood polygon.
        polygon_response = client.post(
            f"{BASE_URL}/layers/{neighborhood_layer['id']}/features",
            json={
                "type": "Feature",
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [[
                        [51.38, 35.68],
                        [51.40, 35.68],
                        [51.40, 35.70],
                        [51.38, 35.70],
                        [51.38, 35.68],
                    ]],
                },
                "properties": {
                    "name": "Test Neighborhood",
                    "neighborhood_id": "TEST-001",
                },
            },
        )

        assert polygon_response.status_code in (200, 201), (
            polygon_response.text
        )

        # Create test service points.
        service_points = [
            [51.3891, 35.6892],
            [51.3900, 35.6892],
            [51.3880, 35.6892],
        ]

        for index, coordinates in enumerate(service_points, start=1):
            response = client.post(
                f"{BASE_URL}/layers/{services_layer['id']}/features",
                json={
                    "type": "Feature",
                    "geometry": {
                        "type": "Point",
                        "coordinates": coordinates,
                    },
                    "properties": {
                        "name": f"Test Service {index}",
                        "fclass": "pharmacy",
                    },
                },
            )

            assert response.status_code in (200, 201), response.text

        yield

    finally:
        # Clean up only the layers created by this fixture.
        for layer in reversed(created_layers):
            client.delete(
                f"{BASE_URL}/layers/{layer['id']}"
            )

# ---------------------------------------------------------
# CONTEXT
# ---------------------------------------------------------


def test_context_at_valid_point(client, context_test_data):
    response = client.get(
        f"{BASE_URL}/context",
        params={
            "lon": 51.389,
            "lat": 35.6892,
            "radius": 500,
            "services_limit": 10,
        },
    )

    assert response.status_code == 200, response.text

    data = response_data(response)

    assert data["location"]["lon"] == 51.389
    assert data["location"]["lat"] == 35.6892

    assert data["neighborhood"] is not None
    assert data["neighborhood"]["properties"]["name"]

    assert data["landcover"]["status"] == "success"
    assert data["landcover"]["data"]["class_code"] == 50

    assert data["ndvi"]["status"] == "success"
    assert -1 <= data["ndvi"]["data"]["ndvi"] <= 1

    assert data["lst"]["status"] == "success"
    assert 28 <= data["lst"]["data"]["lst"] <= 55

    services = data["nearby_services"]

    assert services["type"] == "FeatureCollection"
    assert len(services["features"]) <= 10
    assert services["meta"]["radius_m"] == 500


def test_context_nearby_services_distance(client, context_test_data):
    response = client.get(
        f"{BASE_URL}/context",
        params={
            "lon": 51.389,
            "lat": 35.6892,
            "radius": 500,
            "services_limit": 5,
        },
    )

    assert response.status_code == 200, response.text

    data = response_data(response)
    services = data["nearby_services"]["features"]

    for service in services:
        distance = service["properties"]["distance_m"]
        assert 0 <= distance <= 500


def test_context_outside_tehran(client):
    response = client.get(
        f"{BASE_URL}/context",
        params={
            "lon": 50,
            "lat": 35,
        },
    )

    assert response.status_code == 200, response.text

    data = response_data(response)

    assert data["neighborhood"] is None
    assert data["nearby_services"]["features"] == []

    assert data["landcover"]["status"] == "unavailable"
    assert data["ndvi"]["status"] == "unavailable"
    assert data["lst"]["status"] == "unavailable"


def test_context_invalid_coordinates(client):
    response = client.get(
        f"{BASE_URL}/context",
        params={
            "lon": 200,
            "lat": 35,
        },
    )

    assert response.status_code == 422


def test_context_invalid_radius(client):
    response = client.get(
        f"{BASE_URL}/context",
        params={
            "lon": 51.389,
            "lat": 35.6892,
            "radius": 6000,
        },
    )

    assert response.status_code == 422
