"""Error-response format (API_Contract_Revised.md section 0.2) and HTTP-level behaviour."""
import pytest

# Historical Mock-era contract; run explicitly for gap analysis.
pytestmark = pytest.mark.legacy_contract

from cases import FEATURES, NEARBY, NEAREST, P, WITHIN, POLY
from conftest import known_issue

ERROR_REQUESTS = [
    pytest.param("GET", f"{NEARBY}?lat=abc&lng=51.4&radius=1", None, 422, id="422-type"),
    pytest.param("GET", f"{NEARBY}?lat=35.7&lng=51.4", None, 422, id="422-missing"),
    pytest.param("GET", f"{FEATURES}?bbox=1,2,3", None, 400, id="400-bbox"),
    pytest.param("GET", f"{P}/layers/zz", None, 404, id="404-layer"),
    pytest.param("GET", f"{P}/no/such/route", None, 404, id="404-route"),
    pytest.param("POST", WITHIN, {"geometry": POLY, "limit": 0}, 422, id="422-body"),
]


@pytest.mark.parametrize("method,url,body,status", ERROR_REQUESTS)
class TestErrorEnvelope:
    def _get(self, client, method, url, body):
        return client.request(method, url, json=body) if body is not None else client.request(method, url)

    def test_status_and_json_content_type(self, client, method, url, body, status):
        r = self._get(client, method, url, body)
        assert r.status_code == status
        assert r.headers["content-type"].startswith("application/json")

    def test_envelope_shape(self, client, method, url, body, status):
        j = self._get(client, method, url, body).json()
        assert j["success"] is False
        assert set(j) == {"success", "error"}
        err = j["error"]
        assert isinstance(err["code"], str) and err["code"] == err["code"].upper()
        assert isinstance(err["message"], str) and err["message"]
        assert isinstance(err["details"], list)

    def test_details_have_field_and_issue(self, client, method, url, body, status):
        for d in self._get(client, method, url, body).json()["error"]["details"]:
            assert isinstance(d["field"], str) and d["field"]
            assert isinstance(d["issue"], str) and d["issue"]

    def test_no_internal_information_leaks(self, client, method, url, body, status):
        text = self._get(client, method, url, body).text.lower()
        for needle in ("traceback", "select ", "/home/", "site-packages", "psycopg"):
            assert needle not in text


def test_validation_detail_field_names_are_clean(client):
    """Field names must be the parameter name, not a position or the word 'body'."""
    fields = [d["field"] for d in client.get(f"{NEARBY}?lat=abc&lng=51.4&radius=1").json()["error"]["details"]]
    assert fields == ["lat"]


@known_issue("ISS-02", "malformed JSON reports field '1' (parser offset) instead of a meaningful name / 400")
def test_malformed_json_detail_is_not_a_bare_number(client):
    r = client.post(WITHIN, content="{bad", headers={"content-type": "application/json"})
    assert not any(d["field"].isdigit() for d in r.json()["error"]["details"])


@known_issue("ISS-03", "405 is returned by the framework as {'detail': ...} instead of the standard envelope")
def test_405_uses_standard_envelope(client):
    j = client.delete(f"{P}/health").json()
    assert j.get("success") is False and j["error"]["code"] == "METHOD_NOT_ALLOWED"


def test_405_status_and_allow_header(client):
    r = client.delete(f"{P}/health")
    assert r.status_code == 405
    assert "GET" in r.headers.get("allow", "")


def test_success_envelope(client):
    j = client.get(f"{NEARBY}?lat=35.7&lng=51.4&radius=500").json()
    assert j["success"] is True and "error" not in j
    assert {"count", "total", "limit", "offset"} <= set(j["meta"])


def test_health_contract(client):
    r = client.get(f"{P}/health")
    d = r.json()["data"]
    assert r.status_code == 200
    assert d["status"] == "ok" and d["database"] == "connected"
    assert {"version", "timestamp"} <= set(d)


@pytest.mark.skip(reason="health is hard-coded 'connected' in the mock; the 503 SERVICE_UNAVAILABLE path "
                         "(contract 3.1) needs a real DB dependency to simulate a failure")
def test_health_returns_503_when_database_down(client):
    ...


@known_issue("ISS-20", "responses carry no X-Request-ID header / request_id (Validation spec section 10)")
def test_request_id_header_present(client):
    assert client.get(f"{P}/health").headers.get("x-request-id")


def test_openapi_documents_error_models(client):
    spec = client.get("/openapi.json").json()
    assert "/api/v1/spatial/nearby" in spec["paths"]
    responses = spec["paths"]["/api/v1/spatial/nearby"]["get"]["responses"]
    assert "422" in responses and "404" in responses


def test_pagination_params_documented_with_bounds(client):
    params = {p["name"]: p["schema"] for p in
              client.get("/openapi.json").json()["paths"][FEATURES.replace("l_01", "{layer_id}")]["get"]["parameters"]}
    assert params["limit"]["minimum"] == 1 and params["limit"]["maximum"] == 1000
    assert params["offset"]["minimum"] == 0
