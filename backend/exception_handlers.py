
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException


def error_payload(code: str, message: str, details: list[dict] | None = None):
    return {
        "success": False,
        "error": {
            "code": code,
            "message": message,
            "details": details or [],
        },
    }


async def validation_error_handler(request: Request, exc: RequestValidationError):
    if any(err.get("type") == "json_invalid" for err in exc.errors()):
        return JSONResponse(
            status_code=400,
            content=error_payload("BAD_REQUEST", "Malformed JSON request body."),
        )

    details = []

    for err in exc.errors():
        loc = err.get("loc", ())
        field = ".".join(
            str(x) for x in loc
            if x not in ("body", "query", "path")
        ) or "request"

        details.append({
            "field": field,
            "issue": err.get("msg", "Invalid value."),
        })

    return JSONResponse(
        status_code=422,
        content=error_payload(
            "VALIDATION_ERROR",
            "Request parameters are invalid.",
            details,
        ),
    )


async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    if exc.status_code == 404:
        code = "NOT_FOUND"
        message = "The requested path or resource was not found."

    elif exc.status_code == 405:
        code = "METHOD_NOT_ALLOWED"
        message = "The HTTP method is not allowed for this endpoint."

    elif exc.status_code == 400:
        code = "BAD_REQUEST"
        message = str(exc.detail)

    elif exc.status_code == 415:
        code = "UNSUPPORTED_MEDIA_TYPE"
        message = "Request body must use a supported content type."

    elif exc.status_code == 503:
        code = "DATABASE_UNAVAILABLE"
        message = "Database service is temporarily unavailable."

    else:
        code = "HTTP_ERROR"
        message = str(exc.detail)

    return JSONResponse(
        status_code=exc.status_code,
        content=error_payload(code, message),
        headers=exc.headers,
    )


def register_exception_handlers(app: FastAPI):
    app.add_exception_handler(
        RequestValidationError,
        validation_error_handler,
    )

    app.add_exception_handler(
        StarletteHTTPException,
        http_exception_handler,
    )
