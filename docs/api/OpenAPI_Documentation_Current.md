# Task 13 — Current OpenAPI

Run the app and visit /docs (Swagger), /redoc, or /openapi.json. OpenAPI enrichment documents current routes, parameters, request examples, error envelopes and X-Request-ID metadata.

Export with `python scripts/export_openapi.py`. The live generated schema is authoritative. The previous open OpenAPI PR describes Mock behavior; its authorship is preserved separately and should be reconciled in review. Success examples require seeded real data. Full-schema export, validation and visual Swagger/ReDoc inspection remain acceptance checks in a fully installed runtime.

**Verified in CI:** [run 51761961008](https://github.com/rezakhodadoost/Spatial-API-Backend/actions/runs/51761961008) fetched the live schema, confirmed 25 paths (30 operations), retrieved Swagger and ReDoc HTML and passed the OpenAPI specification validator. The [artifact](https://github.com/rezakhodadoost/Spatial-API-Backend/actions/runs/51761961008/artifacts/17839546031) contains the live generated schema and HTML. Interactive visual review remains separate.
