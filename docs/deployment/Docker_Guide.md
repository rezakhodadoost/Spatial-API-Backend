# Task 14 — Docker guide

Requires Docker Engine and Compose v2. Copy .env.example to .env; choose matching unique credentials in POSTGRES_PASSWORD and DOCKER_DATABASE_URL. URI-encode special password characters. Do not commit .env.

```bash
docker compose config --quiet
docker compose up -d --build --wait
docker compose ps
curl --fail http://127.0.0.1:8000/api/v1/ready
python scripts/smoke_api.py
docker compose logs -f api
docker compose down
```

The API runs as a non-root user and binds to localhost on the host. PostGIS is accessible only within Compose by default. The migration service waits for database health, enables PostGIS and applies versioned idempotent SQL before API startup. The readiness check confirms the extension and required tables. Raster data is mounted read-only. Volume pgdata persists across normal shutdown.

Only for a deliberately disposable environment, `docker compose down -v` removes the database volume permanently. Back up persistent data before applying migrations. Avoid exposing this unauthenticated development API or the database to the public internet.

**Verification:** repository includes CI that builds services and exercises live CRUD; Docker and PostGIS executables were not available in the authoring environment.

**CI evidence (2026-12-25):** [run 51761961008](https://github.com/rezakhodadoost/Spatial-API-Backend/actions/runs/51761961008) built the non-root image, applied 001 and 002, started the database and API, passed readiness, executed live CRUD/spatial smoke and real PostGIS integration against a separate test database. The first run revealed a missing Rasterio shared library and the Dockerfile was corrected.
