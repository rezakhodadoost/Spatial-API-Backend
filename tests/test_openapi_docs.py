"""Keeps the OpenAPI documentation (backend/openapi_docs.py) honest - Task 13.

1. Completeness: every operation has summary, description, tag, documented params, examples.
2. Correctness of the schema: refs resolve, the document is a valid OpenAPI 3.1 file,
   no leftover FastAPI `HTTPValidationError` (our 4xx bodies are `ErrorResponse`).
3. Examples are executable: every documented example is replayed against the real app; HTTP
   status, error code and the *shape* of the body must match. Volatile values (timestamps,
   the created_at of a freshly created layer) are compared by type only.
4. Drift guard: docs/api/openapi.json must equal the schema generated from the code.
   Regenerate with:  python scripts/export_openapi.py
"""
import json
from pathlib import Path

import pytest

from backend.main import app
from backend.openapi_docs import OPS, P, PARAM_DOCS

ROOT = Path(__file__).resolve().parent.parent
SCHEMA = app.openapi()
OPERATIONS = [(m, p, o) for p, item in SCHEMA["paths"].items() for m, o in item.items()]
OP_IDS = [f"{m.upper()} {p}" for m, p, _ in OPERATIONS]


# ------------------------------------------------------------------ helpers
def send_request(client, method, url, json_body=None, raw=None, ctype=None):
    kwargs = {}
    if json_body is not None:
        kwargs["json"] = json_body
    if raw is not None:
        kwargs["content"] = raw
    if ctype:
        kwargs["headers"] = {"content-type": ctype}
    return client.request(method, url, **kwargs)


def resolve(ref: str):
    node = SCHEMA
    for part in ref.lstrip("#/").split("/"):
        node = node[part]
    return node


def walk(node):
    """Yield every dict in the document."""
    if isinstance(node, dict):
        yield node
        for v in node.values():
            yield from walk(v)
    elif isinstance(node, list):
        for v in node:
            yield from walk(v)


def same_shape(expected, actual, path="$"):
    """Recursive structural comparison; scalars are compared by type (None only equals None)."""
    if isinstance(expected, dict):
        assert isinstance(actual, dict), f"{path}: expected object, got {type(actual).__name__}"
        assert set(expected) == set(actual), f"{path}: keys differ: documented={sorted(expected)} actual={sorted(actual)}"
        for k in expected:
            same_shape(expected[k], actual[k], f"{path}.{k}")
    elif isinstance(expected, list):
        assert isinstance(actual, list), f"{path}: expected array, got {type(actual).__name__}"
        assert (len(expected) == 0) == (len(actual) == 0), f"{path}: documented len={len(expected)} actual len={len(actual)}"
        if expected and actual:
            same_shape(expected[0], actual[0], f"{path}[0]")
    elif expected is None:
        assert actual is None, f"{path}: documented null, actual {actual!r}"
    elif isinstance(expected, bool):
        assert actual is expected, f"{path}: documented {expected!r}, actual {actual!r}"
    elif isinstance(expected, (int, float)):
        assert isinstance(actual, (int, float)) and not isinstance(actual, bool), f"{path}: expected number, got {actual!r}"
    else:
        assert isinstance(actual, str), f"{path}: expected string, got {actual!r}"


ALL_EXAMPLES = [(key, ex) for key, op in OPS.items() for ex in op.examples]


# ------------------------------------------------------------------ 1. completeness
def test_every_route_is_documented_and_no_stale_docs():
    routes = {(m, p) for m, p, _ in OPERATIONS}
    assert routes == set(OPS), f"undocumented: {sorted(routes - set(OPS))}  stale docs: {sorted(set(OPS) - routes)}"


@pytest.mark.parametrize("method,path,op", OPERATIONS, ids=OP_IDS)
class TestOperationCompleteness:
    def test_summary_description_tag(self, method, path, op):
        assert op["summary"] and op["summary"] == OPS[(method, path)].summary
        assert len(op["description"]) >= 40
        assert op["tags"] and op["tags"][0] in {t["name"] for t in SCHEMA["tags"]}

    def test_every_parameter_has_description_and_example(self, method, path, op):
        for prm in op.get("parameters", []):
            assert prm.get("description"), f"{prm['name']} has no description"
            assert "example" in prm, f"{prm['name']} has no example"

    def test_responses_documented_with_examples(self, method, path, op):
        for status, resp in op["responses"].items():
            assert resp["description"] not in ("Successful Response", "Validation Error", "خطا."), f"{status}: generic description"
            content = resp["content"]["application/json"]
            assert content["examples"], f"{status}: no example"
        assert str(OPS[(method, path)].ok) in op["responses"]

    def test_error_responses_use_error_envelope(self, method, path, op):
        for status, resp in op["responses"].items():
            if status.startswith(("4", "5")):
                assert resp["content"]["application/json"]["schema"] == {"$ref": "#/components/schemas/ErrorResponse"}

    def test_request_body_has_example(self, method, path, op):
        if "requestBody" in op:
            assert op["requestBody"]["content"]["application/json"]["examples"]


def test_parameter_docs_have_no_unused_entries():
    used = {prm["name"] for _, _, op in OPERATIONS for prm in op.get("parameters", [])}
    assert set(PARAM_DOCS) - used == set(), f"unused PARAM_DOCS entries: {set(PARAM_DOCS) - used}"


def test_all_schema_properties_are_described():
    missing = [f"{name}.{prop}" for name, s in SCHEMA["components"]["schemas"].items()
               for prop, p in s.get("properties", {}).items() if not p.get("description")]
    assert missing == []
    assert all(s.get("description") for s in SCHEMA["components"]["schemas"].values())


def test_info_and_tags():
    assert len(SCHEMA["info"]["description"]) > 500
    assert {t["name"] for t in SCHEMA["tags"]} == {"Health", "Layers", "Features", "Spatial"}
    assert all(t["description"] for t in SCHEMA["tags"])


# ------------------------------------------------------------------ 2. schema correctness
def test_all_refs_resolve():
    for node in walk(SCHEMA):
        if "$ref" in node:
            assert resolve(node["$ref"]) is not None


def test_no_fastapi_default_validation_models():
    text = json.dumps(SCHEMA)
    assert "HTTPValidationError" not in text and "ValidationError" not in SCHEMA["components"]["schemas"]


def test_openapi_document_is_valid():
    validator = pytest.importorskip("openapi_spec_validator", reason="pip install openapi-spec-validator")
    validator.validate(SCHEMA)


def test_swagger_and_redoc_pages_are_served(client):
    assert client.get("/docs").status_code == 200
    assert client.get("/redoc").status_code == 200
    assert client.get("/openapi.json").json() == json.loads(json.dumps(SCHEMA))


def test_documented_bounds_match_schema():
    """The prose tables in the description must agree with the real Pydantic/Query bounds."""
    params = {(p, m): {x["name"]: x["schema"] for x in o.get("parameters", [])} for m, p, o in OPERATIONS}

    def bounds(schema):
        s = next((x for x in schema.get("anyOf", [schema]) if x.get("type") != "null"), schema)
        return (s.get("minimum", s.get("exclusiveMinimum")), s.get("maximum"), s.get("default"))

    assert bounds(params[(f"{P}/layers", "get")]["limit"]) == (1, 100, 20)
    assert bounds(params[(f"{P}/layers/{{layer_id}}/features", "get")]["limit"]) == (1, 1000, 100)
    assert bounds(params[(f"{P}/spatial/nearby", "get")]["limit"]) == (1, 500, 50)
    assert bounds(params[(f"{P}/spatial/nearby", "get")]["radius"])[:2] == (0, 50000)
    assert bounds(params[(f"{P}/spatial/nearest", "get")]["k"]) == (1, 50, 1)
    for name in ("limit",):
        s = SCHEMA["components"]["schemas"]["WithinBody"]["properties"][name]
        assert (s["minimum"], s["maximum"], s["default"]) == (1, 1000, 100)
    buf = SCHEMA["components"]["schemas"]["BufferBody"]["properties"]
    assert buf["distance"]["exclusiveMinimum"] == 0 and buf["distance"]["maximum"] == 100000
    assert (buf["segments"]["minimum"], buf["segments"]["maximum"], buf["segments"]["default"]) == (4, 64, 8)


# ------------------------------------------------------------------ 3. examples are executable
@pytest.mark.parametrize("key,ex", ALL_EXAMPLES, ids=[f"{k[0].upper()} {k[1].replace(P, '')} -> {e.status} {e.name}" for k, e in ALL_EXAMPLES])
def test_example_matches_real_behaviour(client, key, ex):
    r = send_request(client, ex.trigger.method, ex.trigger.url, ex.trigger.json, ex.trigger.raw, ex.trigger.ctype)
    assert r.status_code == ex.status, f"{ex.trigger.method} {ex.trigger.url}: documented {ex.status}, actual {r.status_code}: {r.text[:200]}"
    body = r.json()
    same_shape(ex.value, body)
    if ex.status >= 400:
        assert body["error"]["code"] == ex.value["error"]["code"]
        assert body["error"]["details"] == ex.value["error"]["details"] or ex.value["error"]["details"][0]["field"] == body["error"]["details"][0]["field"]
    else:
        assert body["success"] is True


def test_documented_deterministic_values_match(client):
    """Beyond shape: stable values (ids, meta, bbox, error codes) in key examples are exact."""
    r = client.get(f"{P}/layers/l_01/features?offset=500").json()
    assert r["meta"] == {"count": 0, "total": 1, "limit": 100, "offset": 500}
    assert client.get(f"{P}/layers/l_01").json()["data"] == OPS[("get", f"{P}/layers/{{layer_id}}")].examples[0].value["data"]
    assert client.get(f"{P}/layers/l_01/features/f_1001").json() == OPS[("get", f"{P}/layers/{{layer_id}}/features/{{feature_id}}")].examples[0].value
    assert client.get(f"{P}/spatial/nearest?lat=35.7&lng=51.4").json()["meta"] == {"count": 1, "total": None, "limit": None, "offset": None}


@pytest.mark.parametrize("key,op", list(OPS.items()), ids=[f"{k[0].upper()} {k[1]}" for k in OPS])
def test_request_examples_are_accepted(client, key, op):
    """Every documented request-body example must be a valid request (2xx)."""
    method, path = key
    url = path.replace("{layer_id}", "l_01").replace("{feature_id}", "f_1001")
    for name, ex in op.request_examples.items():
        r = client.request(method.upper(), url, json=ex["value"])
        assert r.status_code == op.ok, f"{name}: {r.status_code} {r.text[:200]}"


def test_documented_not_enforced_limitations_are_still_true(client):
    """The 'current limitations' wording must be retired when the defect is fixed.

    These assertions describe behaviour the docs say is NOT enforced. When one starts failing, the
    code was fixed: update backend/openapi_docs.py (remove the warning) and the matching ISS entry.
    """
    base = f"{P}/layers/l_01/features"
    assert client.get(f"{base}?bbox=0,0,1,1").json()["meta"]["total"] == 1                      # ISS-01
    assert client.get(f"{base}?date=2025-02-30&class=xyz").status_code == 200                    # ISS-10
    assert client.post(base, json={"type": "Feature", "geometry": {"type": "Point", "coordinates": [500, 95]}}).status_code == 201  # ISS-05
    assert client.post(f"{P}/spatial/within", json={"geometry": {"type": "Point", "coordinates": [1, 2]}}).status_code == 200      # ISS-06
    assert client.get(f"{P}/spatial/nearby?lat=48.85&lng=2.35&radius=5").status_code == 200      # ISS-13
    assert "distance_m" not in client.get(f"{P}/spatial/nearby?lat=35.7&lng=51.4&radius=5").json()["data"]["features"][0]["properties"]  # ISS-15
    assert client.delete(f"{P}/health").json() == {"detail": "Method Not Allowed"}               # ISS-03
    assert client.post(f"{P}/spatial/within", content="{bad", headers={"content-type": "application/json"}).status_code == 422       # ISS-02


# ------------------------------------------------------------------ 4. drift guard
def test_exported_openapi_json_is_up_to_date():
    exported = ROOT / "docs" / "api" / "openapi.json"
    assert exported.exists(), "run: python scripts/export_openapi.py"
    assert json.loads(exported.read_text(encoding="utf-8")) == json.loads(json.dumps(SCHEMA)), \
        "docs/api/openapi.json is stale - run: python scripts/export_openapi.py"
