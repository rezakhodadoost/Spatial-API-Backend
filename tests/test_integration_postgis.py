"""Task 12 integration tests against the dedicated PostGIS test database.

These tests seed the independent fixture set from ``tests/fixtures`` (fixed
Tehran data, ``T12 %`` layer names) and verify endpoint behaviour end to end:
status codes, response envelope, headers, spatial filters, pagination and
simplification. They require ``.env.test`` pointing at ``spatial_test_db``
(see ``scripts/prepare_test_db.py``) and skip cleanly without it.
"""
import pytest

from fixtures import loader

pytestmark = pytest.mark.postgis

HOSPITALS = "T12 Hospitals"
PARKS = "T12 Parks"
STREETS = "T12 Streets"


@pytest.fixture(scope="module")
def seeded(database_url):
    ids = loader.seed_fixtures(database_url)
    yield ids
    loader.clear_fixtures(database_url)


def hospital_url(layer_id, query=""):
    return f"/api/v1/layers/{layer_id}/features{query}"


class TestListEnvelopeAndHeaders:
    def test_success_envelope_and_meta(self, postgis_client, seeded):
        response = postgis_client.get(hospital_url(seeded[HOSPITALS]))
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("application/json")
        body = response.json()
        assert body["success"] is True
        assert body["data"]["type"] == "FeatureCollection"
        assert body["meta"]["total"] == loader.HOSPITALS_TOTAL
        assert body["meta"]["limit"] == 100
        assert body["meta"]["offset"] == 0

    def test_request_id_header_always_present(self, postgis_client, seeded):
        response = postgis_client.get(hospital_url(seeded[HOSPITALS]))
        assert response.headers["x-request-id"]
        echoed = postgis_client.get(hospital_url(seeded[HOSPITALS]),
                                    headers={"X-Request-ID": "integration-1"})
        assert echoed.headers["x-request-id"] == "integration-1"

    def test_features_are_geojson_points_in_wgs84(self, postgis_client, seeded):
        body = postgis_client.get(hospital_url(seeded[HOSPITALS])).json()
        for feature in body["data"]["features"]:
            assert feature["type"] == "Feature"
            assert feature["geometry"]["type"] == "Point"
            lng, lat = feature["geometry"]["coordinates"]
            assert 51.0 <= lng <= 51.8 and 35.4 <= lat <= 36.0


class TestSpatialFilters:
    def test_bbox_returns_only_features_inside(self, postgis_client, seeded):
        west, south, east, north = loader.TEST_BBOX
        body = postgis_client.get(hospital_url(
            seeded[HOSPITALS], f"?bbox={west},{south},{east},{north}")).json()
        features = body["data"]["features"]
        assert body["meta"]["total"] == loader.HOSPITALS_INSIDE_BBOX
        for feature in features:
            lng, lat = feature["geometry"]["coordinates"]
            assert west <= lng <= east and south <= lat <= north

    def test_category_filter_is_exact_and_case_sensitive(self, postgis_client, seeded):
        url = hospital_url(seeded[HOSPITALS], "?category=hospital")
        body = postgis_client.get(url).json()
        assert body["meta"]["total"] == loader.HOSPITALS_TOTAL
        lowercase = postgis_client.get(
            hospital_url(seeded[HOSPITALS], "?category=Hospital")).json()
        assert lowercase["meta"]["total"] == 0

    def test_class_filter_matches_fclass_property(self, postgis_client, seeded):
        body = postgis_client.get(
            hospital_url(seeded[HOSPITALS], "?class=pharmacy")).json()
        assert body["meta"]["total"] == loader.PHARMACY_TOTAL

    def test_bbox_and_class_filter_combine(self, postgis_client, seeded):
        west, south, east, north = loader.TEST_BBOX
        url = hospital_url(seeded[HOSPITALS],
                           f"?bbox={west},{south},{east},{north}&class=pharmacy")
        body = postgis_client.get(url).json()
        assert body["meta"]["total"] == loader.PHARMACY_INSIDE_BBOX

    def test_unknown_category_is_empty_not_error(self, postgis_client, seeded):
        body = postgis_client.get(
            hospital_url(seeded[HOSPITALS], "?category=museum")).json()
        assert body["meta"]["total"] == 0
        assert body["data"]["features"] == []

    def test_date_filter_uses_layer_source_date(self, postgis_client, seeded):
        url = hospital_url(seeded[HOSPITALS], f"?date={loader.LAYER_SOURCE_DATE}")
        body = postgis_client.get(url).json()
        assert body["meta"]["total"] == loader.HOSPITALS_TOTAL
        other = postgis_client.get(
            hospital_url(seeded[HOSPITALS], "?date=2020-01-01")).json()
        assert other["meta"]["total"] == 0


class TestPagination:
    def test_pages_do_not_overlap_and_cover_total(self, postgis_client, seeded):
        layer_id = seeded[HOSPITALS]
        seen = []
        for offset in (0, 5, 10):
            body = postgis_client.get(
                hospital_url(layer_id, f"?limit=5&offset={offset}")).json()
            assert body["meta"]["total"] == loader.HOSPITALS_TOTAL
            assert body["meta"]["limit"] == 5 and body["meta"]["offset"] == offset
            seen.extend(f["id"] for f in body["data"]["features"])
        assert len(seen) == loader.HOSPITALS_TOTAL
        assert len(set(seen)) == loader.HOSPITALS_TOTAL

    def test_offset_beyond_total_is_empty(self, postgis_client, seeded):
        body = postgis_client.get(
            hospital_url(seeded[HOSPITALS], "?offset=999")).json()
        assert body["data"]["features"] == []
        assert body["meta"]["total"] == loader.HOSPITALS_TOTAL


class TestErrorBehaviour:
    def test_unknown_layer_is_404(self, postgis_client, seeded):
        response = postgis_client.get("/api/v1/layers/999999/features")
        assert response.status_code == 404
        assert response.json()["error"]["code"] == "NOT_FOUND"

    def test_invalid_bbox_is_400(self, postgis_client, seeded):
        response = postgis_client.get(hospital_url(seeded[HOSPITALS],
                                                   "?bbox=1,2,3"))
        assert response.status_code == 400
        assert response.json()["error"]["code"] == "INVALID_BBOX"

    def test_invalid_limit_is_422(self, postgis_client, seeded):
        response = postgis_client.get(hospital_url(seeded[HOSPITALS], "?limit=0"))
        assert response.status_code == 422
        assert response.json()["error"]["code"] == "VALIDATION_ERROR"

    def test_single_feature_endpoints(self, postgis_client, seeded):
        listing = postgis_client.get(
            hospital_url(seeded[PARKS], "?limit=1")).json()
        feature_id = listing["data"]["features"][0]["id"]
        response = postgis_client.get(
            f"/api/v1/layers/{seeded[PARKS]}/features/{feature_id}")
        assert response.status_code == 200
        feature = response.json()["data"]
        assert feature["type"] == "Feature"
        assert feature["id"] == str(feature_id)

    def test_missing_single_feature_is_404(self, postgis_client, seeded):
        response = postgis_client.get(
            f"/api/v1/layers/{seeded[PARKS]}/features/999999")
        assert response.status_code == 404
        assert response.json()["error"]["code"] == "NOT_FOUND"


class TestSimplification:
    def test_simplify_reduces_redundant_vertex(self, postgis_client, seeded):
        parks_id = seeded[PARKS]
        query = "?bbox=51.30,35.62,51.40,35.72&simplify_tolerance={tol}"
        base = postgis_client.get(hospital_url(parks_id, query.format(tol=0)))
        simplified = postgis_client.get(hospital_url(parks_id, query.format(tol=0.02)))
        assert base.status_code == simplified.status_code == 200
        base_ring = base.json()["data"]["features"][0]["geometry"]["coordinates"][0]
        simple_ring = simplified.json()["data"]["features"][0]["geometry"]["coordinates"][0]
        assert len(base_ring) > len(simple_ring)
        assert simple_ring[0] == simple_ring[-1]  # still a closed ring

    def test_zero_tolerance_returns_full_geometry(self, postgis_client, seeded):
        response = postgis_client.get(hospital_url(seeded[PARKS],
                                                   "?simplify_tolerance=0"))
        ring = response.json()["data"]["features"][0]["geometry"]["coordinates"][0]
        assert len(ring) == 6  # fixture ring: 5 unique vertices + closure


class TestNearbySmoke:
    def test_nearby_returns_sorted_distance_list(self, postgis_client, seeded):
        response = postgis_client.get(
            "/api/v1/spatial/nearby?lat=35.66&lng=51.35&radius=8000")
        assert response.status_code == 200
        features = response.json()["data"]["features"]
        assert features, "seeded hospitals should be found near the center"
        distances = [f["properties"]["distance"] for f in features]
        assert distances == sorted(distances)
        assert all(d >= 0 for d in distances)
