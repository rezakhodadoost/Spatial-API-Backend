"""GeoJSON structure checks (RFC 7946): FeatureCollection / Feature / Geometry / Properties."""
import pytest

# Historical Mock-era contract; run explicitly for gap analysis.
pytestmark = pytest.mark.legacy_contract

from cases import FEATURES, NEAREST, NEARBY, P, POLY, WITHIN, INTERSECTS
from conftest import known_issue

GEOM_TYPES = {"Point", "LineString", "Polygon", "MultiPoint", "MultiLineString", "MultiPolygon"}
TEHRAN = {"lon": (51.05, 51.75), "lat": (35.50, 35.90)}  # study area, Validation spec D3

COLLECTIONS = [
    pytest.param("GET", FEATURES, None, id="list-features"),
    pytest.param("GET", f"{NEARBY}?lat=35.7&lng=51.4&radius=5000", None, id="nearby"),
    pytest.param("GET", f"{NEAREST}?lat=35.7&lng=51.4&k=3", None, id="nearest"),
    pytest.param("POST", WITHIN, {"geometry": POLY}, id="within"),
    pytest.param("POST", INTERSECTS, {"geometry": POLY}, id="intersects"),
]


def _fetch(client, method, url, body):
    r = client.request(method, url, json=body) if body is not None else client.request(method, url)
    assert r.status_code == 200, r.text
    return r.json()


def _first_coordinate(coords):
    while isinstance(coords[0], list):
        coords = coords[0]
    return coords


@pytest.mark.parametrize("method,url,body", COLLECTIONS)
class TestFeatureCollection:
    def test_envelope_and_type(self, client, method, url, body):
        j = _fetch(client, method, url, body)
        assert j["success"] is True
        assert j["data"]["type"] == "FeatureCollection"
        assert isinstance(j["data"]["features"], list)

    def test_no_legacy_crs_member(self, client, method, url, body):
        # RFC 7946 removed the "crs" member; WGS84 lon/lat is implied.
        assert "crs" not in _fetch(client, method, url, body)["data"]

    def test_feature_members(self, client, method, url, body):
        for f in _fetch(client, method, url, body)["data"]["features"]:
            assert f["type"] == "Feature"
            assert isinstance(f["id"], str) and f["id"]
            assert isinstance(f["properties"], dict)
            assert f["geometry"]["type"] in GEOM_TYPES
            assert isinstance(f["geometry"]["coordinates"], list)

    def test_coordinate_order_is_lon_lat(self, client, method, url, body):
        """RFC 7946 section 3.1.1: first two positions are [longitude, latitude].

        The sample data is in Tehran, where lon (~51) differs from lat (~35.7); a
        swapped pair would fall outside the study-area ranges below.
        """
        for f in _fetch(client, method, url, body)["data"]["features"]:
            lon, lat = _first_coordinate(f["geometry"]["coordinates"])[:2]
            assert -180 <= lon <= 180 and -90 <= lat <= 90
            assert TEHRAN["lon"][0] <= lon <= TEHRAN["lon"][1], f"lon={lon} looks like a latitude"
            assert TEHRAN["lat"][0] <= lat <= TEHRAN["lat"][1], f"lat={lat} looks like a longitude"

    def test_meta_count_matches_page(self, client, method, url, body):
        j = _fetch(client, method, url, body)
        assert j["meta"]["count"] == len(j["data"]["features"])


def test_single_feature_endpoint_returns_feature(client):
    j = client.get(f"{FEATURES}/f_1001").json()
    assert j["success"] is True
    assert j["data"]["type"] == "Feature"
    assert j["data"]["id"] == "f_1001"
    assert j["data"]["geometry"]["coordinates"][0] > j["data"]["geometry"]["coordinates"][1]  # lon > lat in Tehran


def test_buffer_returns_polygon_feature(client):
    j = client.post(f"{P}/spatial/buffer", json={"geometry": POLY, "distance": 100}).json()
    assert j["data"]["type"] == "Feature"
    assert j["data"]["geometry"]["type"] in ("Polygon", "MultiPolygon")
    ring = j["data"]["geometry"]["coordinates"][0]
    assert ring[0] == ring[-1], "polygon ring must be closed"
    assert {"distance_m", "area_m2"} <= set(j["data"]["properties"])


def test_get_layer_bbox_is_lon_lat_order(client):
    bbox = client.get(f"{P}/layers/l_01").json()["data"]["bbox"]
    assert len(bbox) == 4
    min_lng, min_lat, max_lng, max_lat = bbox
    assert min_lng < max_lng and min_lat < max_lat
    assert 51 < min_lng < 52 and 35 < min_lat < 36  # Tehran: lon first


@pytest.mark.parametrize("url", [f"{NEARBY}?lat=35.7&lng=51.4&radius=5000", f"{NEAREST}?lat=35.7&lng=51.4&k=3"])
@known_issue("ISS-15", "features lack properties.distance_m required by contract 3.11/3.12")
def test_distance_property_present(client, url):
    for f in client.get(url).json()["data"]["features"]:
        assert isinstance(f["properties"]["distance_m"], (int, float))


@known_issue("ISS-15", "nearest returns partial meta (only count) with null total/limit/offset")
def test_nearest_meta_is_complete(client):
    meta = client.get(f"{NEAREST}?lat=35.7&lng=51.4").json()["meta"]
    assert all(meta.get(k) is not None for k in ("count", "total", "limit", "offset"))


@known_issue("ISS-16", "non-list responses carry a 'meta': null key")
def test_meta_absent_on_non_list_responses(client):
    j = client.get(f"{P}/health").json()
    assert "meta" not in j or j["meta"] is not None
