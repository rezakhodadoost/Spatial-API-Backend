"""Semantic checks for bbox / category / date / class filters, their combinations and pagination.

The mock backend holds a single feature (f_1001, a hospital at lon 51.389, lat 35.6892).
Tests that need more than one record skip themselves and activate automatically once
real data is connected.
"""
import pytest

# Historical Mock-era contract; run explicitly for gap analysis.
pytestmark = pytest.mark.legacy_contract

from cases import FEATURES, NEARBY
from conftest import known_issue

INSIDE = "bbox=51.3,35.6,51.5,35.8"       # contains the sample feature
OUTSIDE = "bbox=0,0,1,1"                  # far away from Tehran (Gulf of Guinea)


def feats(client, query=""):
    r = client.get(f"{FEATURES}?{query}" if query else FEATURES)
    assert r.status_code == 200, r.text
    return r.json()


# ---------------------------------------------------------------- bbox
def test_bbox_inside_returns_feature(client):
    j = feats(client, INSIDE)
    assert [f["id"] for f in j["data"]["features"]] == ["f_1001"]


@known_issue("ISS-01", "bbox filter is not applied: a bbox far from the data still returns the feature")
def test_bbox_outside_returns_nothing(client):
    j = feats(client, OUTSIDE)
    assert j["data"]["features"] == []
    assert j["meta"]["total"] == 0


def test_bbox_results_lie_within_bbox(client):
    min_lng, min_lat, max_lng, max_lat = 51.3, 35.6, 51.5, 35.8
    for f in feats(client, INSIDE)["data"]["features"]:
        lng, lat = f["geometry"]["coordinates"][:2]
        assert min_lng <= lng <= max_lng and min_lat <= lat <= max_lat


# ---------------------------------------------------------------- category
def test_category_match(client):
    j = feats(client, "category=hospital")
    assert j["meta"]["total"] == 1
    assert all(f["properties"]["category"] == "hospital" for f in j["data"]["features"])


@pytest.mark.parametrize("value", ["school", "Hospital", "HOSPITAL"])
def test_category_is_case_sensitive_exact_match(client, value):
    j = feats(client, f"category={value}")
    assert j["data"]["features"] == [] and j["meta"]["total"] == 0


def test_unknown_category_is_empty_not_error(client):
    """Contract 2.6 defines category as a free filter; empty result is 200 (spec D7)."""
    r = client.get(f"{FEATURES}?category=xyz")
    assert r.status_code == 200 and r.json()["data"]["features"] == []


# ---------------------------------------------------------------- combinations
@pytest.mark.parametrize("query,expected_ids", [
    (f"{INSIDE}&category=hospital", ["f_1001"]),
    (f"{INSIDE}&category=school", []),
    (f"{INSIDE}&category=hospital&limit=1&offset=0", ["f_1001"]),
    (f"{INSIDE}&category=hospital&limit=1&offset=1", []),
    ("category=hospital&limit=10&offset=0", ["f_1001"]),
])
def test_combined_filters_and_paging(client, query, expected_ids):
    assert [f["id"] for f in feats(client, query)["data"]["features"]] == expected_ids


@known_issue("ISS-01", "bbox ignored, so bbox + category cannot intersect correctly")
def test_combined_bbox_outside_and_matching_category_is_empty(client):
    assert feats(client, f"{OUTSIDE}&category=hospital")["data"]["features"] == []


def test_invalid_filter_wins_over_valid_one(client):
    """A bad bbox must be rejected even when the other filters are fine."""
    r = client.get(f"{FEATURES}?bbox=1,2,3&category=hospital&limit=5")
    assert r.status_code == 400 and r.json()["error"]["code"] == "INVALID_BBOX"


def test_all_errors_reported_together(client):
    r = client.get(f"{NEARBY}?lat=abc&lng=xyz&radius=0&limit=0")
    fields = {d["field"] for d in r.json()["error"]["details"]}
    assert r.status_code == 422
    assert {"lat", "lng", "radius", "limit"} <= fields


# ---------------------------------------------------------------- date / class (not implemented)
@known_issue("ISS-10", "date filter is not implemented: parameter is silently ignored")
def test_date_filter_excludes_non_matching_records(client):
    j = feats(client, "date=2015-06-23")  # sample feature was created 2025-01-01
    assert j["data"]["features"] == []


@known_issue("ISS-10", "class filter is not implemented: parameter is silently ignored")
def test_class_filter_excludes_non_matching_records(client):
    j = feats(client, "class=water")
    assert j["data"]["features"] == []


# ---------------------------------------------------------------- pagination
def test_meta_reflects_request(client):
    j = feats(client, "limit=7&offset=0")
    assert (j["meta"]["limit"], j["meta"]["offset"]) == (7, 0)
    assert j["meta"]["count"] == len(j["data"]["features"]) <= 7


def test_default_limits_per_endpoint(client):
    assert feats(client)["meta"]["limit"] == 100
    assert client.get(f"{NEARBY}?lat=35.7&lng=51.4&radius=500").json()["meta"]["limit"] == 50
    assert client.get("/api/v1/layers").json()["meta"]["limit"] == 20


def test_offset_beyond_total_is_empty_with_correct_total(client):
    j = feats(client, "offset=500")
    assert j["data"]["features"] == []
    assert j["meta"]["total"] == 1 and j["meta"]["count"] == 0 and j["meta"]["offset"] == 500


def test_total_is_independent_of_page(client):
    assert feats(client, "limit=1&offset=0")["meta"]["total"] == feats(client, "limit=1&offset=1")["meta"]["total"]


def test_pages_do_not_overlap_and_cover_total(client):
    total = feats(client)["meta"]["total"]
    if total < 3:
        pytest.skip(f"mock backend has only {total} feature(s); needs >= 3 seeded features to walk pages")
    seen, offset = [], 0
    while True:
        page = feats(client, f"limit=2&offset={offset}")["data"]["features"]
        if not page:
            break
        seen += [f["id"] for f in page]
        offset += 2
    assert len(seen) == len(set(seen)) == total


def test_nearby_sorted_by_distance(client):
    feats_ = client.get(f"{NEARBY}?lat=35.7&lng=51.4&radius=50000").json()["data"]["features"]
    if len(feats_) < 2:
        pytest.skip("needs >= 2 features within radius")
    d = [f["properties"]["distance_m"] for f in feats_]
    assert d == sorted(d)
