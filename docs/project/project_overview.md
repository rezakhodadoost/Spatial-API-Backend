# Spatial API Backend — Task 6 baseline

A FastAPI/PostGIS backend for managing vector layers and Tehran raster context. Current route groups: health/readiness, layers and features, generic spatial operations, neighborhoods, services, raster access, NDVI, LST, landcover and context.

## Responsibilities (from the supplied Task 6 assignment)

| Task | Owner | Deliverable |
|---|---|---|
| 11 | محمد ماهان شکرانی | PostGIS performance, index migration, pagination, simplification, cache, measured benchmark |
| 12 | عرفان | Unit/integration tests, coverage and regression evidence |
| 13 | علی افشار | OpenAPI and accurate response documentation |
| 14 | مسعود | Docker/API/PostGIS reproducible deployment |
| 15 | مبینا | Logging, correlation and observability |
| Integration | پرنیان | Coordinate PRs, migrations, tests and release |

Baseline: main commit `fb75ba73f2fcefd09baa6ad08568f4b83a3083a4`. Existing validation evidence is preserved as historical evidence. The open Task 13 PR was authored against Mock behavior and must not overwrite live PostGIS behavior.

See [Task 6 plan and acceptance](task_plan.md), [performance](../performance/Task_11_Performance.md), [deployment](../deployment/Docker_Guide.md), [OpenAPI](../api/OpenAPI_Documentation_Current.md), [observability](../deployment/Observability.md), and [verification](../testing/Task_6_Verification.md).
