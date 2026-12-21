"""Export the OpenAPI document to docs/api/openapi.json.

    python scripts/export_openapi.py

Run it after any change to routes, models or backend/openapi_docs.py. tests/test_openapi_docs.py
fails when the exported file is stale, so the published reference can never drift from the code.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from backend.main import app  # noqa: E402

target = ROOT / "docs" / "api" / "openapi.json"
target.parent.mkdir(parents=True, exist_ok=True)
target.write_text(json.dumps(app.openapi(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"wrote {target.relative_to(ROOT)}")
