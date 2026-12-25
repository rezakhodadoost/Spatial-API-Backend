# Task 11 — performance and PostGIS

## Approach
- Existing geometry GiST serves bbox, ST_Intersects and ST_Within. New expression GiST on geom::geography supports ST_DWithin for nearby and context.
- B-tree indexes align with layer_id, category, fclass, source_date and stable ID paging. Review storage/write overhead before production rollout.
- Nearby/nearest expose distance_m in properties and sort by exact geography distance then ID. Full nearest search can still sort many rows; do not assume an index-assisted KNN plan.
- Existing query limits remain bounded (layers 100, features/within/intersects 1000, nearby 500, nearest 50).
- GET /layers/{layer_id}/features?simplify_tolerance=0.001 uses topology-preserving simplification in WGS84 degrees for returned geometry only; default 0 preserves full detail. It is not a meter tolerance or a replacement for original data.
- Raster statistics cache: one successful entry per raster statistics function per process; TTL defaults to 60 seconds, 0 disables it. File path, inode, modification time and size invalidate cached results immediately on the next call. Errors and vector reads are never cached. Multi-worker caches are independent.

## Reproducible benchmark

On a disposable copy with representative data, set DATABASE_URL locally. Run before applying 002:

```bash
python scripts/benchmark_postgis.py --label before --output before.json
psql -d spatial_test_db -f backend/db/migrations/002_performance_indexes.sql
python scripts/benchmark_postgis.py --label after --output after.json
```

Record row counts, index/seq scan, shared hit/read blocks, planning/execution times (three repetitions), query parameters and API payload bytes with/without simplification. Compare medians on identical hardware/data. Index creation can lock writes; use a maintenance window or DBA-reviewed concurrent migration. The benchmark script uses read-only transactions and bounded statement timeout.

**Status:** source changes and benchmark harness supplied; no PostGIS server or representative data available locally, so actual EXPLAIN timings remain pending.
