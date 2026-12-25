# Task 13 — Current OpenAPI

Run the app and visit /docs (Swagger), /redoc, or /openapi.json. OpenAPI enrichment documents current routes, parameters, request examples, error envelopes and X-Request-ID metadata.

Export with `python scripts/export_openapi.py`. The live generated schema is authoritative. The previous open OpenAPI PR describes Mock behavior; its authorship is preserved separately and should be reconciled in review. Success examples require seeded real data. Full-schema export, validation and visual Swagger/ReDoc inspection remain acceptance checks in a fully installed runtime.
