"""Independent prediction service tests: no database, GIS runtime or external model."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient
from backend.exception_handlers import register_exception_handlers
from backend.observability import RequestLoggingMiddleware
from backend.prediction_guard import PredictionRequestGuard
from backend.routers.prediction import router
from backend.services.prediction.catalog import _DEMO_PATH

VALID = {"lat": 35.7, "lon": 51.4, "task": "flood_risk"}


class PredictionServiceTests(unittest.TestCase):
    def setUp(self):
        app = FastAPI()
        app.include_router(router)
        app.add_middleware(PredictionRequestGuard)
        app.add_middleware(RequestLoggingMiddleware)
        register_exception_handlers(app)
        self.client = TestClient(app)
        self.environment = patch.dict(os.environ, {"PREDICTION_ENABLE_DEMO": "false", "PREDICTION_CATALOG_PATH": ""})
        self.environment.start()
        self.addCleanup(self.environment.stop)

    def test_default_no_synthetic_predictions(self):
        self.assertEqual(self.client.get("/api/v1/models").json()["data"], [])
        res = self.client.post("/api/v1/predict", json=VALID)
        self.assertEqual(res.status_code, 404)
        self.assertEqual(res.json()["error"]["code"], "PREDICTION_NOT_AVAILABLE")

    def test_demo_requires_opt_in_and_discloses_source(self):
        with patch.dict(os.environ, {"PREDICTION_ENABLE_DEMO": "true"}):
            result = self.client.post("/api/v1/predict", json=VALID)
            self.assertEqual(result.status_code, 200, result.text)
            data = result.json()["data"]
            self.assertTrue(data["synthetic"])
            self.assertEqual(data["model_version"], "v1.0.0")
            self.assertIn("processing_version", data)
            self.assertIn("Manually authored", data["provenance"])
            self.assertEqual(len(self.client.get("/api/v1/models").json()["data"]), 2)

    def test_date_version_bounds_and_query_rejected(self):
        with patch.dict(os.environ, {"PREDICTION_ENABLE_DEMO":"true"}):
            for extra in ({"lat": 5}, {"lat": "35.7"}, {"lat": True}, {"target_date": "2025/03/21"},
                          {"target_date": "2010-01-01"}, {"model_version":"v999.0.0"}, {"unknown": 1}):
                with self.subTest(extra=extra):
                    self.assertEqual(self.client.post("/api/v1/predict", json={**VALID, **extra}).status_code, 422)
            self.assertEqual(self.client.post("/api/v1/predict", json={**VALID,"target_date":"2025-03-22"}).status_code, 404)
            self.assertEqual(self.client.get("/api/v1/models?unexpected=1").status_code, 400)

    def test_transport_limits_and_malformed(self):
        for body, media, status in ((b"x", "text/plain", 415), (b'{"task":', "application/json", 400),
                                    (b"x"*10241, "application/json", 413)):
            with self.subTest(status=status):
                res = self.client.post("/api/v1/predict", content=body, headers={"Content-Type":media,"X-Request-ID":"prediction-test"})
                self.assertEqual(res.status_code, status)
                self.assertEqual(res.headers["X-Request-ID"], "prediction-test")
                self.assertFalse(res.json()["success"])
        def chunks():
            yield b"x"*8000
            yield b"x"*4000
        self.assertEqual(self.client.post("/api/v1/predict", content=chunks(), headers={"Content-Type":"application/json"}).status_code, 413)
        self.assertEqual(self.client.get("/api/v1/models?x="+"z"*2100).status_code, 414)

    def test_external_catalog_and_overlap(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"catalog.json"
            record = json.loads(_DEMO_PATH.read_text())[0]
            record.update(synthetic=False, source="fixture-provenance-test", provenance="Test-only record")
            path.write_text(json.dumps([record]))
            with patch.dict(os.environ, {"PREDICTION_CATALOG_PATH": str(path)}):
                self.assertEqual(self.client.post("/api/v1/predict", json=VALID).status_code, 200)
                path.write_text(json.dumps([record,{**record,"cell_id":"other"}]))
                self.assertEqual(self.client.post("/api/v1/predict", json=VALID).status_code, 503)
                path.write_text("invalid")
                self.assertEqual(self.client.get("/api/v1/models").status_code, 503)


if __name__ == "__main__":
    unittest.main()
