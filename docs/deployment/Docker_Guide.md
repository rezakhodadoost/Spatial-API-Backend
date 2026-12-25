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
