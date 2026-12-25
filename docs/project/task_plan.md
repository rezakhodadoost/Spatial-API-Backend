# Task 6 — delivery and acceptance checklist

Status as of 2026-12-25. "Implemented" means source is present; "verified" means a test actually ran. Do not equate implementation with deployment.

| Task | Implemented | Remaining evidence |
|---|---|---|
| 11 | 002 performance indexes; distance ordering/values; bounded page sizes; optional topology-preserving simplification; file-aware TTL raster statistics cache; read-only EXPLAIN script | Apply migration to representative data and measure before/after plans, execution/buffer times and payload reduction. |
| 12 | Geometry and properties validation fixes; controlled errors; dedicated test database guard; independent unit/regression suites; Docker-backed smoke and CI | Run full real-data regression with PostGIS and Tehran rasters; collect coverage with the required dependencies. Reconcile historical mock tests. |
| 13 | Current route descriptions, request examples, error/header metadata, schemas for formerly undocumented endpoints, schema exporter | Generate snapshot against installed full app, validate refs/spec and visually inspect Swagger/ReDoc; reconcile the old open PR rather than merge its Mock examples. |
| 14 | Dockerfile, Compose, env template, ignored local data, persistent volume, migration job and readiness probe | Build actual image and verify API to PostGIS connectivity and real data. |
| 15 | JSON request/exception logs, validated correlation IDs, timing, safe internal stack frames, sanitized responses | Verify actual Compose logs and choose production log retention/aggregation and alerting. |

## Integration order

1. Review performance migration and ensure a backup of any persistent DB.
2. Review shared main.py, models, dependency and schema changes; use topic commits and PR review.
3. Start an isolated Compose deployment; confirm /ready then run smoke.
4. Run all independent tests, integration tests against spatial_test_db and actual raster datasets.
5. Produce OpenAPI snapshot and verify Swagger/ReDoc.
6. Run before/after EXPLAIN on identical representative datasets and attach raw outputs.
7. Review logs for secrets and request IDs; only then approve release/merge.

No performance number, coverage percentage or Docker execution result is claimed without evidence. The existing model/prediction routes remain outside this Task 6 scope.

## CI acceptance update — 2026-12-25

The [Task 6 CI run](https://github.com/rezakhodadoost/Spatial-API-Backend/actions/runs/51761961008) produced actual evidence: 14 independent and 42 integration/synthetic tests passed, 62% combined statement coverage, a functioning Docker/PostGIS deployment, valid live OpenAPI, and measured before/after EXPLAIN on 25,000 synthetic points. All five implementation areas are integrated. Remaining release gates: representative real data benchmark/statistics tests, visual Swagger/ReDoc review, historical mock suite reconciliation, production logging/monitoring decisions and PR review.
