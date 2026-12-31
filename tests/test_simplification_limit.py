"""Task 12 tests for output-limit parameters (Task 11 contract surface).

Offline profile: proves the validation boundaries of pagination, query limits
and simplification are enforced before the database gate. Observable
simplification behaviour against seeded fixtures is covered by the
``postgis``-marked tests in ``test_integration_postgis.py``.
"""
import pytest

FEATURES = "/api/v1/layers/1/features"

# Validation is expected to reject these query parameters with 422.
INVALID_PARAMS = [
    {"simplify_tolerance": -0.01},
    {"simplify_tolerance": 0.02},   # documented upper bound is 0.01
    {"limit": 0},
    {"limit": 1001},                # documented upper bound is 1000
    {"offset": -1},
]

# Valid at the exact boundaries: the request must pass validation and only fail
# on the missing offline database (503 DATABASE_UNAVAILABLE).
BOUNDARY_PARAMS = [
    {"simplify_tolerance": 0},
    {"simplify_tolerance": 0.01},
    {"limit": 1},
    {"limit": 1000},
    {"offset": 0},
]

INVALID_BBOXES = [
    "1,2,3",          # wrong number of values
    "a,b,c,d",        # non numeric
    "181,0,182,1",    # longitude out of range
    "50,96,51,97",    # latitude out of range
    "50,36,49,37",    # west > east
    "50,37,51,36",    # south > north
    "nan,0,1,1",      # nonfinite
    "inf,0,1,1",      # nonfinite
]


class TestListParameterValidationOffline:
    def test_invalid_parameters_are_rejected_with_422(self, offline_client):
        for params in INVALID_PARAMS:
            response = offline_client.get(FEATURES, params=params)
            assert response.status_code == 422, (params, response.text)
            body = response.json()
            assert body["success"] is False
            assert body["error"]["code"] == "VALIDATION_ERROR"
            assert body["error"]["details"], params
            assert body["error"]["details"][0]["field"] in set(params)

    def test_boundary_parameters_pass_validation_offline(self, offline_client):
        for params in BOUNDARY_PARAMS:
            response = offline_client.get(FEATURES, params=params)
            assert response.status_code == 503, (params, response.text)
            assert response.json()["error"]["code"] == "DATABASE_UNAVAILABLE"

    def test_invalid_layer_and_feature_ids_are_422(self, offline_client):
        for url in ("/api/v1/layers/0/features",
                    "/api/v1/layers/-5/features",
                    "/api/v1/layers/abc/features",
                    "/api/v1/layers/1/features/0",
                    "/api/v1/layers/1/features/abc"):
            response = offline_client.get(url)
            assert response.status_code == 422, url
            assert response.json()["error"]["code"] == "VALIDATION_ERROR"

    def test_invalid_bbox_reports_400_invalid_bbox(self, offline_client):
        for bbox in INVALID_BBOXES:
            response = offline_client.get(FEATURES, params={"bbox": bbox})
            assert response.status_code == 400, (bbox, response.text)
            body = response.json()
            assert body["error"]["code"] == "INVALID_BBOX"
            assert body["error"]["details"] == []

    def test_valid_bbox_reaches_database_gate_offline(self, offline_client):
        response = offline_client.get(FEATURES,
                                      params={"bbox": "51.30,35.62,51.40,35.72"})
        assert response.status_code == 503
        assert response.json()["error"]["code"] == "DATABASE_UNAVAILABLE"

    def test_create_feature_validates_body_before_database(self, offline_client):
        bad_geometry_type = {
            "type": "Feature",
            "geometry": {"type": "Circle", "coordinates": [51.38, 35.68]},
            "properties": {"name": "bad"},
        }
        response = offline_client.post(FEATURES, json=bad_geometry_type)
        assert response.status_code == 422
        assert response.json()["error"]["code"] == "VALIDATION_ERROR"

    def test_create_feature_rejects_unclosed_polygon_ring(self, offline_client):
        unclosed = {
            "type": "Feature",
            "geometry": {"type": "Polygon", "coordinates": [
                [[51.3, 35.6], [51.4, 35.6], [51.4, 35.7], [51.3, 35.7]],
            ]},
            "properties": {"name": "bad"},
        }
        response = offline_client.post(FEATURES, json=unclosed)
        assert response.status_code == 422
        assert response.json()["error"]["code"] == "VALIDATION_ERROR"

    def test_well_formed_feature_reaches_database_gate_offline(self, offline_client):
        valid = {
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [51.38, 35.68]},
            "properties": {"name": "offline gate"},
        }
        response = offline_client.post(FEATURES, json=valid)
        assert response.status_code == 503
        assert response.json()["error"]["code"] == "DATABASE_UNAVAILABLE"
