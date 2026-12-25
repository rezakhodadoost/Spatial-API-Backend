"""Reject oversized, non-JSON, or malformed transport requests before parsing."""
from starlette.responses import JSONResponse
from backend.exception_handlers import error_payload


class PredictionRequestGuard:
    MAX_BODY = 10 * 1024
    MAX_URL = 2048

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        path = scope.get("path", "")
        if path not in {"/api/v1/predict", "/api/v1/models"}:
            return await self.app(scope, receive, send)

        async def reject(status, code, message):
            await JSONResponse(status_code=status, content=error_payload(code, message))(scope, receive, send)

        url_size = len(scope.get("raw_path", path.encode())) + len(scope.get("query_string", b""))
        if url_size > self.MAX_URL:
            return await reject(414, "URI_TOO_LONG", "Prediction URL exceeds the supported size.")
        if path != "/api/v1/predict" or scope["method"] != "POST":
            return await self.app(scope, receive, send)

        headers = dict(scope.get("headers", []))
        media_type = headers.get(b"content-type", b"").split(b";", 1)[0].strip().lower()
        if media_type != b"application/json":
            return await reject(415, "UNSUPPORTED_MEDIA_TYPE", "Prediction requires application/json.")
        length = headers.get(b"content-length")
        if length is not None:
            try:
                declared = int(length)
                if declared < 0:
                    raise ValueError
            except ValueError:
                return await reject(400, "BAD_REQUEST", "Invalid Content-Length.")
            if declared > self.MAX_BODY:
                return await reject(413, "PAYLOAD_TOO_LARGE", "Prediction body exceeds 10 KiB.")
        body = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            body.extend(message.get("body", b""))
            if len(body) > self.MAX_BODY:
                return await reject(413, "PAYLOAD_TOO_LARGE", "Prediction body exceeds 10 KiB.")
            if not message.get("more_body", False):
                break
        replayed = False

        async def replay():
            nonlocal replayed
            if not replayed:
                replayed = True
                return {"type": "http.request", "body": bytes(body), "more_body": False}
            return await receive()

        await self.app(scope, replay, send)
