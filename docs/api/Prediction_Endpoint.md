# Published model outputs

Task 9 provides request-to-precomputed-result lookup, not live inference or a forecasting system. `GET /api/v1/models` lists published model versions, dates and provenance. `POST /api/v1/predict` accepts JSON such as:

```json
{"lat":35.70,"lon":51.40,"task":"flood_risk"}
```

Optional `model_version` (vX.Y.Z) and `target_date` (YYYY-MM-DD) select a published version/date. Defaults select the highest semantic version and latest published date. The result uses a half-open cell bounding box and includes source, provenance, processing version, model version, target date, label, value and synthetic flag. See Swagger for full request and response schemas.

Without a catalog, models returns an empty list and predict returns 404. Set `PREDICTION_ENABLE_DEMO=true` to explicitly enable the bundled synthetic examples (never real risk assessments). For a real deployment, set `PREDICTION_CATALOG_PATH` to a trusted local catalog; Docker mounts `data/processed/prediction` read-only under `/app/data/processed/prediction`. Follow the schema of [demo catalog](../../backend/services/prediction/demo_catalog.json), replace its entries with verified model outputs, set synthetic false only for genuine results, and preserve model and data provenance. The catalog is bounded to 2 MiB / 10,000 records. Invalid/unavailable catalog returns 503; an unknown explicit model version returns 422, and an unavailable date/task/cell returns 404. Invalid inputs return 400/422, unsupported media type 415, oversized body 413 or URI 414. No user-upload route is implemented; Task 10 is conditional.
