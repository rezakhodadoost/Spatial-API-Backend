"""Read-only EXPLAIN benchmark: run on the same test data before/after migrations."""
import argparse
import json
import os
from pathlib import Path

import psycopg

QUERIES = {
    "bbox": ("SELECT id FROM features WHERE ST_Intersects(geom, ST_MakeEnvelope(%s,%s,%s,%s,4326)) ORDER BY id LIMIT 100",
             (51.3, 35.6, 51.5, 35.8)),
    "nearby": ("SELECT id FROM features WHERE ST_DWithin(geom::geography, ST_SetSRID(ST_MakePoint(%s,%s),4326)::geography,%s) LIMIT 100",
               (51.389, 35.6892, 1000)),
    "class": ("SELECT id FROM features WHERE layer_id=%s AND properties->>'fclass'=%s ORDER BY id LIMIT 100",
              (1, "park")),
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--label", required=True)
    args = parser.parse_args()
    dsn = os.environ.get("DATABASE_URL")
    if not dsn:
        parser.error("Set DATABASE_URL to a disposable benchmark database.")
    with psycopg.connect(dsn) as conn:
        conn.execute("SET TRANSACTION READ ONLY")
        conn.execute("SET LOCAL statement_timeout = '30s'")
        result = {"label": args.label, "feature_count": conn.execute("SELECT COUNT(*) FROM features").fetchone()[0], "queries": {}}
        for name, (query, params) in QUERIES.items():
            runs = [conn.execute("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + query, params).fetchone()[0][0]
                    for _ in range(3)]
            result["queries"][name] = runs
    args.output.write_text(json.dumps(result, indent=2, default=str) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
