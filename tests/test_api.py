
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


def test_get_layer():
    response = client.get("/api/v1/layers/l_01")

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
            "name": "Test Layer",
            "geometry_type": "Point",
            "srid": 4326,
        },
    )

    assert response.status_code == 201
    assert response.json()["data"]["name"] == "Test Layer"


def test_list_features():
    response = client.get("/api/v1/layers/l_01/features")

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


def test_update_feature():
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


def test_intersects():
    response = client.post(
        "/api/v1/spatial/intersects",
        json={
            "geometry": {
                "type": "Point",
                "coordinates": [51.389, 35.6892],
            }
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
    assert response.json()["success"] is False
    assert response.json()["error"]["code"] == "METHOD_NOT_ALLOWED"