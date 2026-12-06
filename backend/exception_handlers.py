
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from backend.api_errors import ApiError
from backend.db.exceptions import (
    DataIntegrityError,
    DatabaseError,
    DatabaseNotConfiguredError,
    DatabaseUnavailableError,
)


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

    else:
        code = "HTTP_ERROR"
        message = str(exc.detail)

    return JSONResponse(
        status_code=exc.status_code,
        content=error_payload(code, message),
        headers=exc.headers,
    )


async def api_error_handler(request: Request, exc: ApiError):
    return JSONResponse(
        status_code=exc.status_code,
        content=error_payload(exc.code, exc.message, exc.details),
    )


async def database_error_handler(request: Request, exc: DatabaseError):
    """Map database-layer errors to safe, generic responses (no internals leaked)."""
    if isinstance(exc, (DatabaseUnavailableError, DatabaseNotConfiguredError)):
        status, code = 503, "DATABASE_UNAVAILABLE"
        message = "The database is temporarily unavailable."
    elif isinstance(exc, DataIntegrityError):
        status, code = 500, "DATA_INCONSISTENT"
        message = "Stored data is inconsistent for this request."
    else:
        status, code = 500, "DATABASE_ERROR"
        message = "The request could not be completed."
    return JSONResponse(status_code=status, content=error_payload(code, message))


def register_exception_handlers(app: FastAPI):
    app.add_exception_handler(
        RequestValidationError,
        validation_error_handler,
    )

    app.add_exception_handler(
        StarletteHTTPException,
        http_exception_handler,
    )

    app.add_exception_handler(ApiError, api_error_handler)
    app.add_exception_handler(DatabaseError, database_error_handler)
