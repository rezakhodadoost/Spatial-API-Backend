"""Task 6: independent tests for cache, correlation, errors and OpenAPI enrichment."""
import json
import logging
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.config.settings import settings
from backend.db import pool as db_pool
from backend.main import app as spatial_app
from backend.observability import RequestLoggingMiddleware
from backend.openapi_docs import install, OPS
from backend.services.raster.cache import raster_statistics_cache


class CacheTests(unittest.TestCase):
    def test_invalidation_and_copy_isolation(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "sample.tif"
            path.write_bytes(b"one")
            calls = []
            @raster_statistics_cache(lambda: path, ttl_seconds=60)
            def stats():
                calls.append(1)
                return {"values": [len(path.read_bytes())]}
            result = stats()
            result["values"].append(99)
            self.assertEqual(stats(), {"values": [3]})
            self.assertEqual(len(calls), 1)
            path.write_bytes(b"changed")
            self.assertEqual(stats(), {"values": [7]})
            self.assertEqual(len(calls), 2)
            path.unlink()
            with self.assertRaises(FileNotFoundError):
                stats()

    def test_expiry_and_disabled_cache(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "sample.tif"
            path.touch()
            calls = []
            @raster_statistics_cache(lambda: path, ttl_seconds=1)
            def stats():
                calls.append(1)
                return len(calls)
            with patch("backend.services.raster.cache.monotonic", side_effect=[0, 0.5, 2, 2.1]):
                self.assertEqual(stats(), 1)
                self.assertEqual(stats(), 1)
                self.assertEqual(stats(), 2)


class ObservabilityTests(unittest.TestCase):
    def setUp(self):
        app = FastAPI()
        app.add_middleware(RequestLoggingMiddleware)

        @app.get("/api/v1/health")
        async def health():
            return {"status": "ok"}

        @app.get("/fail")
        async def fail():
            raise RuntimeError("secret=do-not-log")

        install(app)
        self.client = TestClient(app, raise_server_exceptions=False)

    def test_correlation_and_redaction(self):
        with self.assertLogs("spatial.request", logging.INFO) as events:
            res = self.client.get("/api/v1/health?password=do-not-log", headers={"X-Request-ID":"task6-abc"})
        self.assertEqual(res.headers["X-Request-ID"], "task6-abc")
        self.assertNotIn("do-not-log", "".join(events.output))
        event = json.loads(events.output[-1].split(":", 2)[-1])
        self.assertEqual(event["status_code"], 200)
        self.assertGreaterEqual(event["duration_ms"], 0)

    def test_internal_error_has_request_id_without_secret(self):
        with self.assertLogs("spatial.request", logging.INFO) as events:
            res = self.client.get("/fail", headers={"X-Request-ID":"bad id"})
        self.assertEqual(res.status_code, 500)
        self.assertEqual(res.json()["error"]["code"], "INTERNAL_ERROR")
        self.assertNotEqual(res.headers["X-Request-ID"], "bad id")
        self.assertNotIn("do-not-log", "".join(events.output))

    def test_openapi_correlation_header_and_error_schema(self):
        op = self.client.get("/openapi.json").json()["paths"]["/api/v1/health"]["get"]
        self.assertEqual(op["summary"], OPS[("get","/health")][0])
        self.assertIn("X-Request-ID", op["responses"]["200"]["headers"])
        self.assertEqual(op["responses"]["500"]["content"]["application/json"]["schema"]["$ref"],
                         "#/components/schemas/ErrorResponse")


class OfflineSpatialTests(unittest.TestCase):
    def setUp(self):
        # Even with a real development .env, these tests never open its pool.
        self.settings_patch = patch.object(settings, "DATABASE_URL", "")
        self.settings_patch.start()
        self.addCleanup(self.settings_patch.stop)
        self.client_context = TestClient(spatial_app, raise_server_exceptions=False)
        self.client = self.client_context.__enter__()
        self.addCleanup(self.client_context.__exit__, None, None, None)

    def test_readiness_and_spatial_failure_without_database(self):
        self.assertIsNone(db_pool.pool)
        health = self.client.get("/api/v1/health")
        self.assertEqual(health.status_code, 200)
        self.assertEqual(health.json()["data"]["database"], "not_configured")
        for url in ("/api/v1/ready",
                    "/api/v1/spatial/nearby?lat=35.7&lng=51.4&radius=500"):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 503)
                self.assertEqual(response.json()["error"]["code"], "DATABASE_UNAVAILABLE")

    def test_nearby_rejects_bad_coordinates_before_database_access(self):
        for params in ({"lat": 91, "lng": 51.4, "radius": 500},
                       {"lat": 35.7, "lng": 181, "radius": 500},
                       {"lat": "bad", "lng": 51.4, "radius": 500},
                       {"lat": 35.7, "lng": 51.4, "radius": 0},
                       {"lat": 35.7, "lng": 51.4, "radius": 50001},
                       {"lat": 35.7, "lng": 51.4}):
            with self.subTest(params=params):
                response = self.client.get("/api/v1/spatial/nearby", params=params)
                self.assertEqual(response.status_code, 422, response.text)
                self.assertEqual(response.json()["error"]["code"], "VALIDATION_ERROR")


if __name__ == "__main__":
    unittest.main()
