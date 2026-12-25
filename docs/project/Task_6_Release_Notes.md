# Task 6 — Release candidate

Tasks 11–15 implemented together on `task-6-integration`. PR #6 targets main, preserving team work and existing validation evidence.

- **11:** Geography/filter indexes, deterministic distance order and distances in feature properties, optional WGS84 geometry simplification, bounded file-version-aware TTL raster cache; reproducible before/after EXPLAIN.
- **12:** corrected validation, malformed JSON errors, dedicated database safety, new unit tests, real PostGIS integration and synthetic raster fixtures, coverage and CI evidence.
- **13:** current OpenAPI for all 30 operations, error responses, examples and correlation header schema; validation of live schema and retrieval of Swagger/ReDoc.
- **14:** non-root Docker image, PostGIS database volume, migration job, readiness, CI build and connectivity test.
- **15:** JSON structured logs, request correlation, method/path/status/duration, sanitized exception stack/error response.
- **Integration:** review and verification records, release plan, reproducible workflow. Older OpenAPI PR #5 is preserved because it documents a Mock baseline.

**Observed:** 14 + 42 tests passed, 2 real-data-specific statistics tests deselected, 62% combined statement coverage. [CI evidence](https://github.com/rezakhodadoost/Spatial-API-Backend/actions/runs/51761961008). [Artifacts](https://github.com/rezakhodadoost/Spatial-API-Backend/actions/runs/51761961008/artifacts/17839546031).

This is a release candidate, not a deployed production service. Real Tehran raster verification and representative benchmark, legacy test reconciliation, visual docs review and formal integration approval are still open.
