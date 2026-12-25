"""Database-independent regressions for the current API validation helpers."""
import unittest

from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.exception_handlers import register_exception_handlers
from backend.schemas.models import FeatureCreate, FeatureUpdate, Geometry, WithinBody


POINT = {"type": "Point", "coordinates": [51.389, 35.6892]}
POLYGON = {
    "type": "Polygon",
    "coordinates": [[[51, 35], [52, 35], [52, 36], [51, 35]]],
}


class GeometryTests(unittest.TestCase):
    def test_valid_point_and_polygon(self):
        self.assertEqual(Geometry(**POINT).type, "Point")
        self.assertEqual(WithinBody(geometry=POLYGON).geometry.type, "Polygon")

    def test_bad_positions(self):
        for coordinates in ([51], [51, 35, "bad"], [51, 35, float("nan")],
                            [51, 35, 1, 2], [181, 35], [51, True]):
            with self.subTest(coordinates=coordinates), self.assertRaises(ValidationError):
                Geometry(type="Point", coordinates=coordinates)

    def test_polygon_ring_closed_in_all_dimensions(self):
        with self.assertRaises(ValidationError):
            Geometry(type="Polygon", coordinates=[[[0, 0, 2], [1, 0, 2],
                                                     [1, 1, 2], [0, 0, 3]]])

    def test_within_rejects_points(self):
        with self.assertRaises(ValidationError):
            WithinBody(geometry=POINT)


class PropertiesTests(unittest.TestCase):
    def test_valid_create_and_update(self):
        self.assertEqual(FeatureCreate(type="Feature", geometry=POINT,
                                      properties={"name": "sample"}).properties["name"], "sample")
        self.assertEqual(FeatureUpdate(properties={"category": "test"}).properties["category"], "test")

    def test_create_and_update_share_constraints(self):
        for properties in ({"name": 1}, {"name": "x"*201}, {"category": "x"*51},
                           {"payload": "x"*11000}, {"value": float("inf")}):
            with self.subTest(properties=properties):
                with self.assertRaises(ValidationError):
                    FeatureCreate(type="Feature", geometry=POINT, properties=properties)
                with self.assertRaises(ValidationError):
                    FeatureUpdate(properties=properties)


class ErrorTests(unittest.TestCase):
    def setUp(self):
        app = FastAPI()
        register_exception_handlers(app)

        @app.post("/feature")
        def create(body: FeatureCreate):
            return body

        self.client = TestClient(app)

    def test_malformed_json_is_400(self):
        result = self.client.post("/feature", content="{bad", headers={"Content-Type": "application/json"})
        self.assertEqual(result.status_code, 400)
        self.assertEqual(result.json()["error"]["code"], "BAD_REQUEST")

    def test_invalid_field_is_422(self):
        result = self.client.post("/feature", json={})
        self.assertEqual(result.status_code, 422)
        self.assertEqual(result.json()["error"]["code"], "VALIDATION_ERROR")

    def test_method_not_allowed_preserves_header(self):
        result = self.client.get("/feature")
        self.assertEqual(result.status_code, 405)
        self.assertIn("POST", result.headers.get("allow", ""))
        self.assertEqual(result.json()["error"]["code"], "METHOD_NOT_ALLOWED")


if __name__ == "__main__":
    unittest.main()
