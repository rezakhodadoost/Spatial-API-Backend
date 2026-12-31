"""Task 12 HTTP-level tests for the request-correlation middleware (Mobina's
logging scope): X-Request-ID contract, structured log events, level mapping,
exception logging without secret leakage, and header hygiene.

A minimal FastAPI app is used so middleware behaviour is tested in isolation
from database availability.
"""
import json
import logging
import uuid

import pytest
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient

from backend.exception_handlers import register_exception_handlers
from backend.observability import REQUEST_ID, RequestLoggingMiddleware

LOGGER_NAME = "spatial.request"


def make_app() -> FastAPI:
    app = FastAPI()
    app.add_middleware(RequestLoggingMiddleware)
    register_exception_handlers(app)

    @app.get("/api/v1/health")
    async def health():
        return {"status": "ok"}

    @app.get("/api/v1/fail")
    async def fail():
        raise RuntimeError("secret=do-not-log")

    @app.get("/api/v1/sets-own-header")
    async def sets_own_header():
        return JSONResponse({"ok": True}, headers={"X-Request-ID": "bogus-from-app"})

    return app


@pytest.fixture
def client():
    with TestClient(make_app(), raise_server_exceptions=False) as test_client:
        yield test_client


class _ListHandler(logging.Handler):
    """Collect formatted records the same way assertLogs would."""

    def __init__(self):
        super().__init__()
        self.records = []

    def emit(self, record):
        self.records.append(
            f"{record.levelname}:{record.name}:{record.getMessage()}")


@pytest.fixture
def events():
    handler = _ListHandler()
    logger = logging.getLogger(LOGGER_NAME)
    logger.addHandler(handler)
    try:
        yield handler
    finally:
        logger.removeHandler(handler)


def find_event(events, name) -> dict:
    for line in events.records:
        payload = line.split(":", 2)[-1]
        if f'"event": "{name}"' in payload:
            return json.loads(payload)
    raise AssertionError(f"event {name!r} not found in {events.records!r}")


# ---------------------------------------------------------------- id pattern
class TestRequestIdPattern:
    @pytest.mark.parametrize("value", [
        "task6-abc", "A" * 64, "req.1-2_3", uuid.uuid4().hex, "0",
    ])
    def test_accepts_supported_ids(self, value):
        assert REQUEST_ID.fullmatch(value)

    @pytest.mark.parametrize("value", [
        "", "bad id", "x" * 65, "عرفان", "<script>", "id\n", "id;drop",
    ])
    def test_rejects_unsafe_ids(self, value):
        assert not REQUEST_ID.fullmatch(value)


# ---------------------------------------------------------------- header contract
class TestRequestIdHeader:
    @pytest.mark.parametrize("request_id", ["task6-abc", "A" * 64, uuid.uuid4().hex])
    def test_valid_id_is_echoed(self, client, request_id):
        response = client.get("/api/v1/health", headers={"X-Request-ID": request_id})
        assert response.status_code == 200
        assert response.headers["X-Request-ID"] == request_id

    # Note: non-ASCII values (e.g. Persian text) cannot be transmitted at all:
    # httpx rejects them client-side, so only encodable invalid ids are listed.
    @pytest.mark.parametrize("request_id", ["bad id", "x" * 65, "bad*id!", ""])
    def test_invalid_id_is_regenerated(self, client, request_id):
        response = client.get("/api/v1/health", headers={"X-Request-ID": request_id})
        returned = response.headers["X-Request-ID"]
        assert returned != request_id
        assert REQUEST_ID.fullmatch(returned)

    def test_missing_id_is_generated(self, client):
        response = client.get("/api/v1/health")
        generated = response.headers["X-Request-ID"]
        assert REQUEST_ID.fullmatch(generated)
        assert len(generated) == 32  # uuid4().hex

    def test_generated_ids_are_unique_per_request(self, client):
        first = client.get("/api/v1/health").headers["X-Request-ID"]
        second = client.get("/api/v1/health").headers["X-Request-ID"]
        assert first != second

    def test_app_set_header_is_replaced_by_canonical_id(self, client):
        response = client.get("/api/v1/sets-own-header",
                              headers={"X-Request-ID": "valid-echo-me"})
        values = response.headers.get_list("X-Request-ID")
        assert len(values) == 1
        assert values[0] == "valid-echo-me"
        assert "bogus-from-app" not in values


# ---------------------------------------------------------------- log structure
class TestRequestLogEvents:
    def test_http_request_event_structure(self, client, events):
        client.get("/api/v1/health", headers={"X-Request-ID": "struct-1"})
        event = find_event(events, "http_request")
        assert set(event) >= {"timestamp", "level", "event", "request_id",
                              "method", "path", "status_code", "duration_ms"}
        assert event["request_id"] == "struct-1"
        assert event["method"] == "GET"
        assert event["path"] == "/api/v1/health"
        assert event["status_code"] == 200
        assert event["duration_ms"] >= 0

    def test_unmatched_route_logs_placeholder_path(self, client, events):
        response = client.get("/api/v1/does-not-exist")
        assert response.status_code == 404
        event = find_event(events, "http_request")
        assert event["path"] == "<unmatched>"

    @pytest.mark.parametrize("url,expected_level", [
        ("/api/v1/health", "INFO"),
        ("/api/v1/does-not-exist", "WARNING"),
        ("/api/v1/fail", "ERROR"),
    ])
    def test_log_level_maps_to_status_class(self, client, events, url, expected_level):
        client.get(url)
        event = find_event(events, "http_request")
        assert event["level"] == expected_level

    def test_json_logs_parse_as_single_lines(self, client, events):
        client.get("/api/v1/health")
        for line in events.records:
            payload = line.split(":", 2)[-1]
            json.loads(payload)  # every record is one valid JSON document


# ---------------------------------------------------------------- error logging
class TestExceptionLogging:
    def test_internal_error_envelope_and_event(self, client, events):
        response = client.get("/api/v1/fail")
        assert response.status_code == 500
        body = response.json()
        assert body["success"] is False
        assert body["error"]["code"] == "INTERNAL_ERROR"
        assert body["error"]["details"] == []

        event = find_event(events, "request_exception")
        assert event["exception_type"] == "RuntimeError"
        assert event["request_id"] == response.headers["X-Request-ID"]
        assert isinstance(event["stack"], list) and event["stack"]
        assert set(event["stack"][0]) == {"file", "line", "function"}

    def test_exception_message_never_reaches_logs_or_body(self, client, events):
        response = client.get("/api/v1/fail")
        text = "".join(events.records) + response.text
        assert "secret=do-not-log" not in text
        assert "RuntimeError" not in response.text


# ---------------------------------------------------------------- redaction
class TestLogRedaction:
    def test_sensitive_query_parameters_are_not_logged(self, client, events):
        client.get("/api/v1/health?password=hunter2&token=topsecret")
        text = "".join(events.records)
        assert "hunter2" not in text and "topsecret" not in text

    def test_request_body_is_never_logged(self, client, events):
        client.post("/api/v1/sets-own-header",
                    json={"password": "hunter2", "note": "body-payload"})
        text = "".join(events.records)
        assert "hunter2" not in text and "body-payload" not in text

    def test_stack_entries_carry_no_source_lines(self, client, events):
        client.get("/api/v1/fail")
        text = "".join(events.records)
        assert "raise RuntimeError" not in text
