"""Task 12 unit tests: service logic, data conversion and the prediction catalog.

No database and no HTTP layer: these cover the pure functions of the services
that endpoints delegate to (Task 12 scope: services, data conversion and
processing logic).
"""
import pytest
from pydantic import ValidationError

from backend.schemas.prediction import PredictionRecord, PredictionRequest
from backend.services.mock_data import FEATURE, FC, LAYER
from backend.services.prediction.catalog import (
    UnknownModel,
    _version_key,
    available_models,
    lookup,
)
from backend.services.vector import vector_service


# ---------------------------------------------------------------- geometry mapping
class TestGeometryTypeMapping:
    @pytest.mark.parametrize("geojson_type,sql_type", [
        ("Point", "POINT"),
        ("LineString", "LINESTRING"),
        ("Polygon", "POLYGON"),
        ("Mixed", "GEOMETRY"),
    ])
    def test_known_types_map_to_sql(self, geojson_type, sql_type):
        assert vector_service._validate_geometry_type(geojson_type) == sql_type
        assert vector_service.GEOMETRY_MAPPING[geojson_type] == sql_type

    def test_none_is_preserved(self):
        assert vector_service._validate_geometry_type(None) is None

    @pytest.mark.parametrize("value", ["point", "POINT", "Circle", "", "MultiPolygon"])
    def test_unknown_type_raises_value_error(self, value):
        with pytest.raises(ValueError, match="Invalid geometry type"):
            vector_service._validate_geometry_type(value)


# ---------------------------------------------------------------- feature conversion
class TestFeatureFromRow:
    def test_converts_json_geometry_string(self):
        from backend.services.feature_service import _feature_from_row

        row = {
            "id": 42,
            "geometry": '{"type": "Point", "coordinates": [51.389, 35.6892]}',
            "properties": {"name": "hospital", "category": "hospital"},
        }
        feature = _feature_from_row(row)
        assert feature["type"] == "Feature"
        assert feature["id"] == "42"
        assert feature["geometry"]["coordinates"] == [51.389, 35.6892]
        assert feature["properties"]["category"] == "hospital"

    def test_geometry_dict_passes_through(self):
        from backend.services.feature_service import _feature_from_row

        geometry = {"type": "Point", "coordinates": [51.0, 35.0]}
        feature = _feature_from_row({"id": "7", "geometry": geometry, "properties": None})
        assert feature["geometry"] is geometry
        assert feature["properties"] == {}

    def test_geometry_dict_model_dump_is_used(self):
        from backend.services.feature_service import _geometry_dict

        class FakeModel:
            def model_dump(self):
                return {"type": "Point", "coordinates": [1.0, 2.0]}

        assert _geometry_dict(FakeModel()) == {"type": "Point", "coordinates": [1.0, 2.0]}
        plain = {"type": "Point", "coordinates": [3.0, 4.0]}
        assert _geometry_dict(plain) is plain


class TestMockDataShape:
    def test_layer_shape(self):
        assert LAYER["geometry_type"] in {"Point", "LineString", "Polygon", "Mixed"}
        assert LAYER["srid"] == 4326

    def test_feature_is_wgs84_point(self):
        lng, lat = FEATURE["geometry"]["coordinates"]
        assert -180 <= lng <= 180 and -90 <= lat <= 90

    def test_collection_contains_feature(self):
        assert FC["type"] == "FeatureCollection"
        assert FEATURE in FC["features"]


# ---------------------------------------------------------------- prediction catalog
def make_cell(cell_id, bbox, *, task="flood_risk", version="v1.0.0",
              target_date="2024-05-01", processing_version="p1",
              source="s", provenance="p", synthetic=False):
    return PredictionRecord(
        task=task, model_version=version, target_date=target_date,
        processing_version=processing_version, cell_id=cell_id, bbox=bbox,
        value=0.5, label="l", source=source, provenance=provenance,
        synthetic=synthetic,
    )


def make_request(lon, lat, **overrides):
    base = {"lat": lat, "lon": lon, "task": "flood_risk"}
    base.update(overrides)
    return PredictionRequest(**base)


CELL_A = (51.10, 35.60, 51.20, 35.70)
CELL_B = (51.20, 35.60, 51.30, 35.70)


class TestVersionKey:
    def test_numeric_semantic_ordering(self):
        assert _version_key("v1.2.3") == (1, 2, 3)
        assert _version_key("v1.10.0") > _version_key("v1.9.9")
        assert _version_key("v2.0.0") > _version_key("v1.99.99")

    def test_latest_version_wins(self):
        versions = ["v1.0.0", "v1.10.0", "v1.9.0"]
        assert max(versions, key=_version_key) == "v1.10.0"


class TestAvailableModels:
    def test_groups_by_identity_and_sorts_dates(self):
        records = [
            make_cell("a", CELL_A, target_date="2024-05-02"),
            make_cell("b", CELL_B, target_date="2024-05-01"),
            make_cell("c", CELL_A, version="v2.0.0", target_date="2024-05-01"),
        ]
        models = available_models(records)
        assert len(models) == 2
        first = next(m for m in models if m.model_version == "v1.0.0")
        assert first.target_dates == ["2024-05-01", "2024-05-02"]
        assert first.task == "flood_risk" and first.synthetic is False

    def test_synthetic_flag_is_part_of_identity(self):
        records = [
            make_cell("a", CELL_A),
            make_cell("b", CELL_B, synthetic=True),
        ]
        models = available_models(records)
        assert len(models) == 2
        assert {m.synthetic for m in models} == {True, False}


class TestCatalogLookup:
    def test_returns_none_for_unknown_task(self):
        records = [make_cell("a", CELL_A)]
        assert lookup(make_request(51.15, 35.65, task="landcover_change"), records) is None

    def test_point_inside_cell_matches(self):
        match = lookup(make_request(51.15, 35.65), [make_cell("a", CELL_A)])
        assert match is not None and match.cell_id == "a"

    def test_point_outside_all_cells_is_none(self):
        assert lookup(make_request(51.60, 35.80), [make_cell("a", CELL_A)]) is None

    def test_half_open_cells_prevent_dual_matches(self):
        records = [make_cell("a", CELL_A), make_cell("b", CELL_B)]
        # Exactly on the shared edge belongs to the eastern cell only.
        match = lookup(make_request(51.20, 35.65), records)
        assert match.cell_id == "b"

    def test_default_version_is_highest(self):
        records = [
            make_cell("a", CELL_A, version="v1.0.0"),
            make_cell("c", CELL_A, version="v2.0.0"),
        ]
        match = lookup(make_request(51.15, 35.65), records)
        assert match.model_version == "v2.0.0"

    def test_requested_version_is_respected(self):
        records = [
            make_cell("a", CELL_A, version="v1.0.0"),
            make_cell("c", CELL_A, version="v2.0.0"),
        ]
        match = lookup(make_request(51.15, 35.65, model_version="v1.0.0"), records)
        assert match.model_version == "v1.0.0"

    def test_unknown_requested_version_raises(self):
        records = [make_cell("a", CELL_A)]
        with pytest.raises(UnknownModel):
            lookup(make_request(51.15, 35.65, model_version="v9.9.9"), records)

    def test_default_target_date_is_latest_for_version(self):
        records = [
            make_cell("a", CELL_A, target_date="2024-05-01"),
            make_cell("b", CELL_B, target_date="2024-05-02"),
        ]
        match = lookup(make_request(51.25, 35.65), records)
        assert match is not None and match.target_date == "2024-05-02"

    def test_explicit_target_date_filters_cells(self):
        records = [
            make_cell("a", CELL_A, target_date="2024-05-01"),
            make_cell("b", CELL_B, target_date="2024-05-02"),
        ]
        match = lookup(make_request(51.15, 35.65, target_date="2024-05-01"), records)
        assert match.cell_id == "a"

    def test_overlapping_published_cells_are_rejected(self):
        records = [
            make_cell("a", CELL_A, target_date="2024-05-01"),
            make_cell("b", (51.15, 35.60, 51.25, 35.70), target_date="2024-05-01"),
        ]
        with pytest.raises(Exception):  # CatalogUnavailable: ambiguous output
            lookup(make_request(51.16, 35.65), records)

    def test_invalid_record_rejected_by_schema(self):
        with pytest.raises(ValidationError):
            make_cell("bad", (200.0, 35.6, 201.0, 35.7))
