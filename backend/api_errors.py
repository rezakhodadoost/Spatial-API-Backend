"""Client-side (4xx) API errors shared by the Task 4 routers.

They are rendered by backend.exception_handlers with the project's standard
error envelope: {"success": false, "error": {"code", "message", "details"}}.
"""

from __future__ import annotations


class ApiError(Exception):
    status_code = 400
    code = "BAD_REQUEST"

    def __init__(self, message: str, details: list[dict] | None = None):
        super().__init__(message)
        self.message = message
        self.details = details or []


class InvalidBBoxError(ApiError):
    status_code = 400
    code = "INVALID_BBOX"  # same code the existing features endpoint uses


class BBoxTooLargeError(ApiError):
    status_code = 400
    code = "BBOX_TOO_LARGE"


class ValidationFailedError(ApiError):
    status_code = 422
    code = "VALIDATION_ERROR"

    def __init__(self, field: str, issue: str, message: str = "Request parameters are invalid."):
        super().__init__(message, [{"field": field, "issue": issue}])
