
import asyncio
import os
from pathlib import Path
from uuid import uuid4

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


BASE_URL = "/api/v1"


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def response_data(response):
    """Extract data from the standard API response envelope."""
    body = response.json()

    if isinstance(body, dict) and "data" in body:
        return body["data"]

    return body


def create_layer(client, name=None):
    """Create a temporary Point layer for a test."""
    if name is None:
        name = f"pytest_layer_{uuid4().hex[:12]}"

    response = client.post(
        f"{BASE_URL}/layers",
        json={
            "name": name,
            "description": "Automated test layer",
            "geometry_type": "Point",
            "srid": 4326,
        },
    )

    assert response.status_code in (200, 201), response.text

    data = response_data(response)
    assert "id" in data, response.text

    return data


@pytest.fixture
def test_layer(client):
    """Create and automatically remove a temporary layer."""
    layer = create_layer(client)

    yield layer

    layer_id = layer["id"]
    cleanup_response = client.delete(
        f"{BASE_URL}/layers/{layer_id}"
    )

    assert cleanup_response.status_code in (
        200,
        204,
        404,
    ), cleanup_response.text


def create_feature(client, layer_id, name=None):
    """Create a Point feature inside the given layer."""
    if name is None:
        name = f"pytest_feature_{uuid4().hex[:8]}"

    response = client.post(
        f"{BASE_URL}/layers/{layer_id}/features",
        json={
            "type": "Feature",
            "geometry": {
                "type": "Point",
                "coordinates": [51.389, 35.6892],
            },
            "properties": {
                "name": name,
                "category": "test",
            },
        },
    )

    assert response.status_code in (200, 201), response.text

    return response_data(response)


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
        f"{BASE_URL}/layers/{layer_id}/features/{feature_id}",
        json={
            "properties": {
                "name": "Updated test feature",
                "category": "updated",
            }
        },
    )

    assert response.status_code == 200, response.text

    data = response_data(response)
    assert data["properties"]["name"] == "Updated test feature"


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

    assert response.status_code == 200, response.text

    data = response_data(response)
    assert data is not None


def test_buffer(client):
    response = client.post(
        f"{BASE_URL}/spatial/buffer",
        json={
            "geometry": {
                "type": "Point",
                "coordinates": [51.389, 35.6892],
            },
            "distance": 100,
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


def test_method_not_allowed(client):
    response = client.patch(
        f"{BASE_URL}/health"
    )

    assert response.status_code == 405
