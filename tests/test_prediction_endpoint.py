"""Prediction / Model endpoint tests (task owner: Parnian Peymani).

POST /api/v1/predict and GET /api/v1/models do not exist in backend/main.py yet, so every
test here is a *pending* xfail (ISS-11). They are written from
docs/api/Validation_Specification_Revised.md (V17-V20, S01-S09, S17, S21-S24, S28) and become
active checks as soon as the endpoint is merged. When it exists, remove the module-level
marker; error `code` strings are deliberately NOT asserted because the error envelope is
still undecided (ISS-12) - only HTTP status and `success=false` are.

Request contract assumed (Validation spec E8):
    POST /api/v1/predict   {"lat": float, "lon": float, "task": "flood_risk|landcover_change",
                            "model_version": "vX.Y.Z" (opt), "target_date": "YYYY-MM-DD" (opt)}
"""
import pytest

from cases import P

pytestmark = [
    pytest.mark.pending_feature,
    pytest.mark.xfail(reason="ISS-11: /predict and /models are not implemented yet", strict=False),
]

URL = f"{P}/predict"
VALID = {"lat": 35.7, "lon": 51.4, "task": "flood_risk"}


def post(client, body=None, **kw):
    return client.post(URL, json=body, **kw) if body is not None else client.post(URL, **kw)


def assert_error(r, status):
    assert r.status_code == status, r.text
    assert r.json()["success"] is False
    assert r.json()["error"]["code"]


def test_valid_prediction(client):
    r = post(client, VALID)
    assert r.status_code == 200
    j = r.json()
    assert j["success"] is True and j["data"]


def test_valid_prediction_with_optional_fields(client):
    r = post(client, {**VALID, "model_version": "v1.0.0", "target_date": "2025-03-21"})
    if r.status_code == 404:  # only acceptable as "nothing precomputed", never as "no such route"
        assert r.json()["error"]["code"] == "PREDICTION_NOT_AVAILABLE"
    else:
        assert r.status_code == 200 and r.json()["success"] is True


@pytest.mark.parametrize("field", ["lat", "lon", "task"])
def test_missing_required_field(client, field):
    body = {k: v for k, v in VALID.items() if k != field}
    assert_error(post(client, body), 422)


@pytest.mark.parametrize("patch", [
    {"lat": 95}, {"lat": -91}, {"lon": 180.5}, {"lon": -200},
    {"lat": "abc"}, {"lon": None}, {"lat": 48.85, "lon": 2.35},
], ids=["lat95", "lat-91", "lon180.5", "lon-200", "lat-abc", "lon-null", "outside-tehran"])
def test_invalid_coordinates(client, patch):
    assert_error(post(client, {**VALID, **patch}), 422)


@pytest.mark.parametrize("task", ["", "xyz", "FLOOD_RISK", 5])
def test_invalid_task(client, task):
    assert_error(post(client, {**VALID, "task": task}), 422)


@pytest.mark.parametrize("target_date", ["2025/03/21", "2025-02-30", "2010-01-01", "2030-01-01", "1405-08-20", ""])
def test_invalid_target_date(client, target_date):
    assert_error(post(client, {**VALID, "target_date": target_date}), 422)


@pytest.mark.parametrize("version", ["1.0", "v1", "latest", ""])
def test_invalid_model_version(client, version):
    assert_error(post(client, {**VALID, "model_version": version}), 422)


def test_unknown_field_rejected(client):
    assert_error(post(client, {**VALID, "foo": 1}), 422)


def test_malformed_json(client):
    assert_error(post(client, content="{bad", headers={"content-type": "application/json"}), 400)


def test_wrong_content_type(client):
    assert_error(post(client, content="x", headers={"content-type": "text/plain"}), 415)


def test_body_too_large(client):
    assert_error(post(client, {**VALID, "task": "x" * 20000}), 413)


def test_get_not_allowed(client):
    assert_error(client.get(URL), 405)


def test_models_list(client):
    r = client.get(f"{P}/models")
    assert r.status_code == 200 and r.json()["success"] is True


def test_models_rejects_query_parameters(client):
    assert_error(client.get(f"{P}/models?foo=1"), 400)
