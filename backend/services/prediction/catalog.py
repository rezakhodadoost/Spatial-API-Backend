"""Bounded read-only catalog; no forecasting or fabricated production results."""
import json
import os
from pathlib import Path
from collections import defaultdict
from functools import lru_cache

from pydantic import TypeAdapter, ValidationError
from backend.schemas.prediction import PredictionRecord, PredictionRequest, ModelDescriptor

_MAX_BYTES = 2 * 1024 * 1024
_MAX_RECORDS = 10000
_ADAPTER = TypeAdapter(list[PredictionRecord])
_DEMO_PATH = Path(__file__).with_name("demo_catalog.json")


class CatalogUnavailable(RuntimeError):
    pass


class UnknownModel(ValueError):
    pass


def _version_key(version: str):
    return tuple(int(part) for part in version[1:].split("."))


@lru_cache(maxsize=4)
def _load(path: str, modified_ns: int, size: int, allow_synthetic: bool):
    try:
        with open(path, "rb") as stream:
            raw = stream.read(_MAX_BYTES + 1)
        if len(raw) > _MAX_BYTES:
            raise ValueError("Catalog exceeds limit")
        payload = json.loads(raw)
        if not isinstance(payload, list) or len(payload) > _MAX_RECORDS:
            raise ValueError("Invalid catalog record count")
        records = _ADAPTER.validate_python(payload)
        if any(record.synthetic for record in records) and not allow_synthetic:
            raise ValueError("Synthetic records must be explicitly enabled")
        seen = set()
        for rec in records:
            key = (rec.task, rec.model_version, rec.target_date, rec.cell_id)
            if key in seen:
                raise ValueError("Duplicate prediction cell")
            seen.add(key)
        return tuple(records)
    except (OSError, ValueError, ValidationError) as exc:
        raise CatalogUnavailable("Prediction catalog is invalid or unreadable") from exc


def load_catalog():
    configured = os.getenv("PREDICTION_CATALOG_PATH", "").strip()
    demo = os.getenv("PREDICTION_ENABLE_DEMO", "false").strip().lower() in {"1", "true", "yes"}
    if configured:
        path = Path(configured)
    elif demo:
        path = _DEMO_PATH
    else:
        return ()
    try:
        resolved = path.resolve(strict=True)
        st = resolved.stat()
        if not resolved.is_file() or st.st_size > _MAX_BYTES:
            raise ValueError("Invalid catalog size")
        return _load(str(resolved), st.st_mtime_ns, st.st_size, demo)
    except (OSError, ValueError) as exc:
        raise CatalogUnavailable("Prediction catalog is invalid or unreadable") from exc


def available_models(records):
    groups = defaultdict(list)
    for record in records:
        key = (record.task, record.model_version, record.processing_version, record.source,
               record.provenance, record.synthetic)
        groups[key].append(record.target_date)
    return [
        ModelDescriptor(task=key[0], model_version=key[1], processing_version=key[2],
                        source=key[3], provenance=key[4], synthetic=key[5],
                        target_dates=sorted(set(dates)))
        for key, dates in sorted(groups.items())
    ]


def lookup(request: PredictionRequest, records):
    task_rows = [r for r in records if r.task == request.task]
    if not task_rows:
        return None
    versions = {r.model_version for r in task_rows}
    version = request.model_version or max(versions, key=_version_key)
    if version not in versions:
        raise UnknownModel("Requested model version is not available")
    version_rows = [r for r in task_rows if r.model_version == version]
    target = request.target_date or max(r.target_date for r in version_rows)
    matches = []
    for row in version_rows:
        if row.target_date != target:
            continue
        west, south, east, north = row.bbox
        # Half-open cells prevent dual matches on a common cell boundary.
        if west <= request.lon < east and south <= request.lat < north:
            matches.append(row)
    if len(matches) > 1:
        raise CatalogUnavailable("Overlapping published prediction cells")
    return matches[0] if matches else None
