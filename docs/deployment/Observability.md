# Task 15 — request logging and observability

The API emits JSON lines with timestamp, level, event, request_id, method, route template, status_code and duration_ms. Log level is controlled by LOG_LEVEL (default INFO). The API accepts a valid X-Request-ID (1–64 ASCII letters, numbers, dot, underscore or hyphen) or generates one, and returns it in the response.

Illustrative log shape (not captured production evidence):

```json
{"event":"http_request","request_id":"task6-smoke","method":"GET","path":"/api/v1/health","status_code":200,"duration_ms":1.2,"level":"INFO"}
```

Unexpected errors produce a sanitized 500 envelope and an internal record with exception type and stack frame filenames, functions and line numbers. Messages/source lines, query strings, bodies, authorization headers and connection strings are not logged by this middleware. Docker disables Uvicorn access logs to avoid duplicate raw URL entries. Avoid sending credentials in Request IDs or URLs. A response whose streaming already began cannot be replaced; the exception propagates, so review external/server log redaction as well. Model version is not relevant until prediction is implemented.

Production follow-up: choose central log ingestion, access control, retention, alert thresholds, and external tracing. No monitoring infrastructure is provisioned.
