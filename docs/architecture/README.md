# Spatial API architecture

![Architecture](architecture.svg)

Client requests enter FastAPI, where Pydantic and transport guards validate input and middleware tracks request IDs. Read/write vector services use parameterized PostGIS queries with spatial indexes and bounded paging. Raster services read locally mounted GeoTIFFs; their statistic cache uses file revision and TTL. Prediction is a read-only lookup of independently published model outputs, with date, cell, model version and processing version. It does not train a model or invent missing results.

Docker Compose starts PostGIS, applies migrations and starts the non-root API. CI tests both local validation and a temporary real PostGIS database with clearly labeled synthetic inputs. Real data preparation is offline, with metadata and QA recorded before publication.

Regenerate: `dot -Tsvg docs/architecture/architecture.dot -o docs/architecture/architecture.svg`.
