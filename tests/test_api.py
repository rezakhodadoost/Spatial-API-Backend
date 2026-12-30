"""Integration tests against a dedicated PostgreSQL/PostGIS database."""
import os
import psycopg
from uuid import uuid4

import pytest

import backend.services.context_service as context_service

BASE_URL = "/api/v1"
pytestmark = pytest.mark.postgis


@pytest.fixture(scope="module")
def client(postgis_client):
    return postgis_client


def response_data(response):
    """Extract data from the standard API response envelope."""
    body = response.json()

    if isinstance(body, dict) and "data" in body:
        return body["data"]

    return body


def create_layer(client, name=None, geometry_type="Point"):
    if name is None:
        name = f"pytest_layer_{uuid4().hex[:12]}"

    response = client.post(
        f"{BASE_URL}/layers",
        json={
            "name": name,
            "description": "Automated test layer",
            "geometry_type": geometry_type,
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


def create_feature(client, layer_id, name=None, properties=None):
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
                **(properties or {}),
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


def test_filter_features_by_class(client, test_layer):
    layer_id = test_layer["id"]

    create_feature(
        client,
        layer_id,
        properties={"fclass": "pharmacy"},
    )
    create_feature(
        client,
        layer_id,
        properties={"fclass": "school"},
    )

    response = client.get(
        f"{BASE_URL}/layers/{layer_id}/features",
        params={"class": "pharmacy"},
    )

    assert response.status_code == 200, response.text

    data = response_data(response)
    assert data["type"] == "FeatureCollection"
    assert len(data["features"]) == 1
    assert data["features"][0]["properties"]["fclass"] == "pharmacy"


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


def test_postgis_ready(client):
    response = client.get(f"{BASE_URL}/ready")
    assert response.status_code == 200, response.text
    assert response.json() == {"success": True, "data": {"status": "ready"}}


def test_nearby(client, test_layer):
    layer_id = test_layer["id"]
    feature = create_feature(client, layer_id)
    response = client.get(
        f"{BASE_URL}/spatial/nearby",
        params={"lat": 35.6892, "lng": 51.389, "radius": 500, "layer_id": layer_id},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["success"] is True
    assert body["data"]["type"] == "FeatureCollection"
    assert body["meta"]["count"] == body["meta"]["total"] == 1
    assert body["data"]["features"][0]["id"] == feature["id"]
    assert body["data"]["features"][0]["properties"]["distance_m"] == pytest.approx(0, abs=1e-3)

    outside = client.get(
        f"{BASE_URL}/spatial/nearby",
        params={"lat": 35.7, "lng": 51.4, "radius": 500, "layer_id": layer_id},
    )
    assert outside.status_code == 200, outside.text
    assert outside.json()["meta"]["total"] == 0
    assert outside.json()["data"]["features"] == []


def test_nearby_pagination(client, test_layer):
    layer_id = test_layer["id"]
    first = create_feature(client, layer_id, properties={"category": "clinic"})
    second = create_feature(client, layer_id, properties={"category": "clinic"})
    create_feature(client, layer_id, properties={"category": "school"})
    params = {"lat": 35.6892, "lng": 51.389, "radius": 500,
              "layer_id": layer_id, "category": "clinic", "limit": 1}
    ids = []
    for offset in (0, 1):
        response = client.get(f"{BASE_URL}/spatial/nearby",
                              params={**params, "offset": offset})
        assert response.status_code == 200, response.text
        body = response.json()
        assert body["meta"] == {"count": 1, "total": 2, "limit": 1, "offset": offset}
        ids.append(body["data"]["features"][0]["id"])
    assert set(ids) == {first["id"], second["id"]}


def test_nearest(client, test_layer):
    layer_id = test_layer["id"]
    feature = create_feature(client, layer_id)
    response = client.get(
        f"{BASE_URL}/spatial/nearest",
        params={"lat": 35.6892, "lng": 51.389, "layer_id": layer_id, "k": 1},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["meta"]["count"] == 1
    assert body["data"]["features"][0]["id"] == feature["id"]
    assert body["data"]["features"][0]["properties"]["distance_m"] == pytest.approx(0, abs=1e-3)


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


# ---------------------------------------------------------
# NDVI
# ---------------------------------------------------------


@pytest.mark.skipif(os.getenv("TASK6_SYNTHETIC_RASTERS") == "1",
                    reason="Exact statistics require the original real NDVI dataset.")
def test_ndvi_statistics(client, ndvi_raster):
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


def test_ndvi_at_valid_point(client, ndvi_raster):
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


def test_ndvi_outside_raster(client, ndvi_raster):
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


@pytest.mark.skipif(os.getenv("TASK6_SYNTHETIC_RASTERS") == "1",
                    reason="Exact statistics require the original real LST dataset.")
def test_lst_statistics(client, lst_raster):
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


def test_lst_at_valid_point(client, lst_raster):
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


def test_lst_outside_raster(client, lst_raster):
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


def test_context_at_valid_point(client, ndvi_raster, lst_raster, landcover_raster, context_test_data):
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


def test_combined_feature_filters(client, test_layer):
    layer_id = test_layer["id"]

    create_feature(
        client,
        layer_id,
        properties={
            "fclass": "pharmacy",
            "category": "health",
        },
    )

    create_feature(
        client,
        layer_id,
        properties={
            "fclass": "school",
            "category": "education",
        },
    )

    # Test 1: class + bbox
    response = client.get(
        f"{BASE_URL}/layers/{layer_id}/features",
        params={
            "class": "pharmacy",
            "bbox": "51.38,35.68,51.40,35.70",
        },
    )

    assert response.status_code == 200, response.text
    data = response_data(response)

    assert len(data["features"]) == 1
    assert data["features"][0]["properties"]["fclass"] == "pharmacy"

    # Test 2: class + category
    response = client.get(
        f"{BASE_URL}/layers/{layer_id}/features",
        params={
            "class": "pharmacy",
            "category": "health",
        },
    )

    assert response.status_code == 200, response.text
    data = response_data(response)

    assert len(data["features"]) == 1
    properties = data["features"][0]["properties"]

    assert properties["fclass"] == "pharmacy"
    assert properties["category"] == "health"


def test_filter_features_by_date(client, test_layer, database_url):
    layer_id = test_layer["id"]

    # Set source_date directly in the test database.
    with psycopg.connect(database_url) as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                UPDATE layers
                SET source_date = %s
                WHERE id = %s
                """,
                ("2021-09-14", layer_id),
            )
            assert cursor.rowcount == 1

    create_feature(
        client,
        layer_id,
        properties={"fclass": "pharmacy"},
    )

    # Matching date should return the feature.
    response = client.get(
        f"{BASE_URL}/layers/{layer_id}/features",
        params={"date": "2021-09-14"},
    )

    assert response.status_code == 200, response.text
    data = response_data(response)
    assert len(data["features"]) == 1

    # Non-matching date should return no features.
    response = client.get(
        f"{BASE_URL}/layers/{layer_id}/features",
        params={"date": "2021-09-13"},
    )

    assert response.status_code == 200, response.text
    data = response_data(response)
    assert len(data["features"]) == 0

    # Invalid date should be rejected by API validation.
    response = client.get(
        f"{BASE_URL}/layers/{layer_id}/features",
        params={"date": "2021-13-40"},
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    "bbox",
    [
        "51.38,35.68,51.40",          # Missing coordinate
        "abc,35.68,51.40,35.70",      # Non-numeric value
        "181,35.68,182,35.70",        # Longitude out of range
        "51.40,35.70,51.38,35.68",    # Reversed coordinates
        "51.38,91,51.40,92",          # Latitude out of range
        "NaN,35.68,51.40,35.70",       # NaN coordinate
        "51.38,35.68,Infinity,35.70", # Infinite coordinate
    ],
)
def test_invalid_bbox_returns_400(client, test_layer, bbox):
    response = client.get(
        f"{BASE_URL}/layers/{test_layer['id']}/features",
        params={"bbox": bbox},
    )

    assert response.status_code == 400, response.text
    body = response.json()
    assert body["error"]["code"] == "INVALID_BBOX"
