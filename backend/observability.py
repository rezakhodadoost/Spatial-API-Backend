"""Request correlation and sanitized structured JSON logging."""
import json
import logging
import os
import re
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from starlette.responses import JSONResponse

LOGGER = logging.getLogger("spatial.request")
REQUEST_ID = re.compile(r"[A-Za-z0-9._-]{1,64}\Z")


def configure_logging():
    if not LOGGER.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(message)s"))
        LOGGER.addHandler(handler)
    level = os.getenv("LOG_LEVEL", "INFO").upper()
    if level not in {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}:
        raise ValueError("Invalid LOG_LEVEL")
    LOGGER.setLevel(level)
    LOGGER.propagate = False


def emit(level, event, **fields):
    LOGGER.log(level, json.dumps({
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "level": logging.getLevelName(level),
        "event": event,
        **fields,
    }, ensure_ascii=False))


class RequestLoggingMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        incoming = dict(scope.get("headers", [])).get(b"x-request-id", b"").decode("ascii", "ignore")
        request_id = incoming if REQUEST_ID.fullmatch(incoming) else uuid4().hex
        scope.setdefault("state", {})["request_id"] = request_id
        started = time.perf_counter()
        status = 500
        sent = False

        async def wrapped_send(message):
            nonlocal status, sent
            if message["type"] == "http.response.start":
                status = message["status"]
                sent = True
                headers = [(k, v) for k, v in message.get("headers", []) if k.lower() != b"x-request-id"]
                headers.append((b"x-request-id", request_id.encode("ascii")))
                message["headers"] = headers
            await send(message)

        try:
            await self.app(scope, receive, wrapped_send)
        except Exception as exc:
            # No exception message/source lines: SQL, credentials and input can appear there.
            emit(logging.ERROR, "request_exception", request_id=request_id,
                 exception_type=type(exc).__name__,
                 stack=[{"file": Path(f.filename).name, "line": f.lineno, "function": f.name}
                        for f in traceback.extract_tb(exc.__traceback__)])
            if sent:
                raise
            response = JSONResponse(status_code=500, content={
                "success": False, "error": {"code": "INTERNAL_ERROR",
                "message": "An unexpected error occurred.", "details": []}})
            await response(scope, receive, wrapped_send)
        finally:
            emit(logging.INFO if status < 400 else logging.WARNING if status < 500 else logging.ERROR,
                 "http_request", request_id=request_id, method=scope["method"],
                 path=getattr(scope.get("route"), "path", "<unmatched>"),
                 status_code=status, duration_ms=round((time.perf_counter() - started) * 1000, 3))
