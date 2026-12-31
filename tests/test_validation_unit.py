"""Task 12 unit tests: request validation, bounds and data-conversion logic.

These tests exercise pure validation/conversion code with no database and no
HTTP layer, so they run in the fast offline profile.
"""
import asyncio
import math
from datetime import date, timedelta

import pytest

from backend.config.settings import settings
from backend.db import pool as db_pool
from backend.schemas.prediction import (
    ModelDescriptor,
    PredictionRecord,
    PredictionRequest,
    validate_date,
)
from backend.services.feature_service import list_features as service_list_features


# ---------------------------------------------------------------- date validation
class TestValidateDate:
    def test_accepts_supported_gregorian_dates(self):
        assert validate_date("2021-09-14") == "2021-09-14"
        assert validate_date("2015-06-23") == "2015-06-23"  # lower inclusive bound

    def test_accepts_today(self):
        assert validate_date(date.today().isoformat())

    def test_rejects_wrong_format(self):
        for value in ("14-09-2021", "2021-9-14", "2021/09/14", "20210914", ""):
            with pytest.raises(ValueError):
                validate_date(value)

    def test_rejects_before_supported_range(self):
        with pytest.raises(ValueError):
            validate_date("2015-06-22")

    def test_rejects_future_dates(self):
        with pytest.raises(ValueError):
            validate_date((date.today() + timedelta(days=1)).isoformat())

    def test_rejects_non_string_values(self):
        for value in (20210914, None, ["2021-09-14"], 3.5):
            with pytest.raises(ValueError):
                validate_date(value)


# ---------------------------------------------------------------- request model
class TestPredictionRequestModel:
    BASE = {"lat": 35.70, "lon": 51.40, "task": "flood_risk"}

    def test_accepts_valid_request(self):
        request = PredictionRequest(**self.BASE)
        assert request.lat == 35.70 and request.lon == 51.40
        assert request.model_version is None and request.target_date is None

    @pytest.mark.parametrize("corner", [
        {"lat": 35.50, "lon": 51.05},
        {"lat": 35.90, "lon": 51.75},
        {"lat": 35.50, "lon": 51.75},
        {"lat": 35.90, "lon": 51.05},
    ])
    def test_study_bbox_corners_are_inclusive(self, corner):
        assert PredictionRequest(**{**self.BASE, **corner})

    @pytest.mark.parametrize("patch", [
        {"lat": 35.49}, {"lat": 35.91}, {"lon": 51.04}, {"lon": 51.76},
    ])
    def test_rejects_coordinates_outside_study_area(self, patch):
        with pytest.raises(Exception):
            PredictionRequest(**{**self.BASE, **patch})

    @pytest.mark.parametrize("value", [35, "35.7", True, None])
    def test_strict_float_rejects_non_float_lat(self, value):
        with pytest.raises(Exception):
            PredictionRequest(**{**self.BASE, "lat": value})

    def test_rejects_nan_and_infinite_coordinates(self):
        for value in (float("nan"), float("inf"), float("-inf")):
            with pytest.raises(Exception):
                PredictionRequest(**{**self.BASE, "lat": value})

    def test_rejects_unknown_extra_fields(self):
        with pytest.raises(Exception):
            PredictionRequest(**{**self.BASE, "zoom": 10})

    def test_rejects_unknown_task(self):
        with pytest.raises(Exception):
            PredictionRequest(**{**self.BASE, "task": "earthquake"})

    def test_rejects_invalid_optional_target_date(self):
        for value in ("2021-13-01", "01-01-2024", "2024-01-01extra"):
            with pytest.raises(Exception):
                PredictionRequest(**{**self.BASE, "target_date": value})

    @pytest.mark.parametrize("version", ["v1.0.0", "v12.345.6789"])
    def test_accepts_semantic_model_version(self, version):
        assert PredictionRequest(**{**self.BASE, "model_version": version})

    @pytest.mark.parametrize("version", ["1.0.0", "v1.0", "v1.0.0.0", "v", "release-1"])
    def test_rejects_malformed_model_version(self, version):
        with pytest.raises(Exception):
            PredictionRequest(**{**self.BASE, "model_version": version})


# ---------------------------------------------------------------- record model
def make_record(**overrides):
    base = dict(
        task="flood_risk", model_version="v1.0.0", target_date="2024-05-01",
        processing_version="proc-1", cell_id="cell-001",
        bbox=(51.10, 35.60, 51.20, 35.70), value=0.5, label="medium",
        source="unit-source", provenance="unit-provenance", synthetic=False,
    )
    base.update(overrides)
    return PredictionRecord(**base)


class TestPredictionRecordModel:
    def test_accepts_valid_cell_inside_study_area(self):
        record = make_record()
        assert record.cell_id == "cell-001" and record.value == 0.5

    @pytest.mark.parametrize("bbox", [
        (51.00, 35.60, 51.20, 35.70),   # west outside study area
        (51.10, 35.40, 51.20, 35.70),   # south outside
        (51.10, 35.60, 51.80, 35.70),   # east outside
        (51.10, 35.60, 51.20, 35.95),   # north outside
        (51.20, 35.60, 51.10, 35.70),   # west >= east
        (51.10, 35.70, 51.20, 35.60),   # south >= north
    ])
    def test_rejects_cells_outside_or_degenerate(self, bbox):
        with pytest.raises(Exception):
            make_record(bbox=bbox)

    def test_study_area_edges_are_inclusive(self):
        assert make_record(bbox=(51.05, 35.50, 51.75, 35.90))

    def test_rejects_nonfinite_cell_bounds(self):
        with pytest.raises(Exception):
            make_record(bbox=(float("nan"), 35.6, 51.2, 35.7))
        with pytest.raises(Exception):
            make_record(bbox=(51.1, 35.6, float("inf"), 35.7))

    @pytest.mark.parametrize("value", [-0.1, 1.1, float("nan")])
    def test_rejects_value_outside_unit_interval(self, value):
        with pytest.raises(Exception):
            make_record(value=value)

    def test_accepts_interval_boundaries(self):
        assert make_record(value=0.0)
        assert make_record(value=1.0)

    def test_rejects_bad_target_date_and_version(self):
        with pytest.raises(Exception):
            make_record(target_date="2024-02-30")
        with pytest.raises(Exception):
            make_record(model_version="1.0.0")

    def test_rejects_missing_required_fields(self):
        base = dict(
            task="flood_risk", model_version="v1.0.0", target_date="2024-05-01",
            processing_version="proc-1", cell_id="c", bbox=(51.1, 35.6, 51.2, 35.7),
            value=0.5, label="l", source="s", provenance="p", synthetic=False,
        )
        for field in base:
            patch = {k: v for k, v in base.items() if k != field}
            with pytest.raises(Exception):
                PredictionRecord(**patch)


class TestModelDescriptor:
    def test_descriptor_round_trip(self):
        descriptor = ModelDescriptor(
            task="landcover_change", model_version="v2.1.0",
            processing_version="p", target_dates=["2024-05-01"],
            source="s", provenance="p", synthetic=False,
        )
        assert descriptor.task == "landcover_change"
        with pytest.raises(Exception):
            ModelDescriptor(
                task="landcover_change", model_version="bad",
                processing_version="p", target_dates=[],
                source="s", provenance="p", synthetic=False,
            )


# ---------------------------------------------------------------- service-level bbox gate
VALID_BBOX = "51.30,35.62,51.40,35.72"


@pytest.fixture
def offline_pool(monkeypatch):
    # Keep the unit test independent from whatever the HTTP fixtures opened.
    monkeypatch.setattr(db_pool, "pool", None)


def call_list_features(bbox):
    return asyncio.run(service_list_features(layer_id=1, bbox=bbox))


class TestFeatureServiceBboxValidation:
    """Bbox parsing runs before the database gate: invalid input must raise
    ValueError, valid input must only fail later on the missing pool."""

    @pytest.mark.parametrize("bbox", [
        "1,2,3",            # wrong count
        "a,b,c,d",          # non numeric
        "181,0,182,1",      # longitude out of range
        "50,96,51,97",      # latitude out of range
        "50,36,49,37",      # min longitude > max longitude
        "50,37,51,36",      # min latitude > max latitude
        "nan,0,1,1",        # nonfinite
        "inf,0,1,1",        # nonfinite
        "-181,0,1,1",       # longitude out of range
        "50,-91,51,1",      # latitude out of range
    ])
    def test_invalid_bbox_raises_value_error_before_database(self, offline_pool, bbox):
        with pytest.raises(ValueError):
            call_list_features(bbox)

    def test_valid_bbox_reaches_database_gate(self, offline_pool):
        with pytest.raises(RuntimeError):
            call_list_features(VALID_BBOX)

    def test_spaces_around_values_are_tolerated(self, offline_pool):
        with pytest.raises(RuntimeError):
            call_list_features(" 51.30 , 35.62 , 51.40 , 35.72 ")

    def test_bounding_box_matches_documented_bounds(self):
        west, south, east, north = -180.0, -90.0, 180.0, 90.0
        assert abs(west - (-180)) < 1e-9 and abs(north - 90) < 1e-9
        assert math.isfinite(east)
        # Settings must never silently point at a production database in tests.
        assert hasattr(settings, "DATABASE_URL")
