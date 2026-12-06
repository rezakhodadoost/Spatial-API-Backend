"""GeoJSON (RFC 7946) helpers and a validator used by services and tests.

Conventions
-----------
* Coordinates are always ``[longitude, latitude]`` in WGS84 (EPSG:4326), as the
  RFC requires. (Task 4's text mentions "[latitude, longitude]" in one place and
  "longitude then latitude" in another; the RFC order is the only one that works
  with GeoJSON tools such as QGIS, so it is used everywhere.)
* A collection is ``{"type": "FeatureCollection", "features": [...]}`` and every
  feature has ``type``, ``id`` (stable), ``geometry`` and ``properties``.
"""

from __future__ import annotations

import math
from typing import Any

GEOMETRY_TYPES = {
    "Point", "MultiPoint", "LineString", "MultiLineString", "Polygon", "MultiPolygon",
}


def make_feature(feature_id: str, geometry: dict, properties: dict[str, Any]) -> dict:
    return {"type": "Feature", "id": feature_id, "geometry": geometry, "properties": properties}


def make_feature_collection(features: list[dict]) -> dict:
    return {"type": "FeatureCollection", "features": features}


def _check_position(pos: Any, path: str, problems: list[str]) -> None:
    if not isinstance(pos, (list, tuple)) or len(pos) < 2:
        problems.append(f"{path}: position must be [lon, lat]")
        return
    lon, lat = pos[0], pos[1]
    if not all(isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) for v in (lon, lat)):
        problems.append(f"{path}: coordinates must be finite numbers")
        return
    if not -180 <= lon <= 180:
        problems.append(f"{path}: longitude {lon} out of range (is the order [lat, lon]?)")
    if not -90 <= lat <= 90:
        problems.append(f"{path}: latitude {lat} out of range")


def _check_ring(ring: Any, path: str, problems: list[str]) -> None:
    if not isinstance(ring, list) or len(ring) < 4:
        problems.append(f"{path}: linear ring needs at least 4 positions")
        return
    for i, pos in enumerate(ring):
        _check_position(pos, f"{path}[{i}]", problems)
    if list(ring[0])[:2] != list(ring[-1])[:2]:
        problems.append(f"{path}: ring is not closed")


def validate_geometry(geom: Any, path: str = "geometry") -> list[str]:
    problems: list[str] = []
    if not isinstance(geom, dict) or geom.get("type") not in GEOMETRY_TYPES:
        return [f"{path}: invalid or missing geometry type"]
    kind, coords = geom["type"], geom.get("coordinates")
    if coords in (None, [], ()):
        return [f"{path}: empty geometry"]
    if kind == "Point":
        _check_position(coords, f"{path}.coordinates", problems)
    elif kind == "MultiPoint":
        for i, p in enumerate(coords):
            _check_position(p, f"{path}.coordinates[{i}]", problems)
    elif kind == "LineString":
        for i, p in enumerate(coords):
            _check_position(p, f"{path}.coordinates[{i}]", problems)
    elif kind == "MultiLineString":
        for j, line in enumerate(coords):
            for i, p in enumerate(line):
                _check_position(p, f"{path}.coordinates[{j}][{i}]", problems)
    elif kind == "Polygon":
        for j, ring in enumerate(coords):
            _check_ring(ring, f"{path}.coordinates[{j}]", problems)
    elif kind == "MultiPolygon":
        for k, poly in enumerate(coords):
            for j, ring in enumerate(poly):
                _check_ring(ring, f"{path}.coordinates[{k}][{j}]", problems)
    return problems


def validate_feature_collection(fc: Any) -> list[str]:
    """Return a list of problems (empty list = valid)."""
    if not isinstance(fc, dict) or fc.get("type") != "FeatureCollection":
        return ["type must be 'FeatureCollection'"]
    features = fc.get("features")
    if not isinstance(features, list):
        return ["'features' must be an array"]
    problems: list[str] = []
    seen_ids: set = set()
    for i, f in enumerate(features):
        path = f"features[{i}]"
        if not isinstance(f, dict) or f.get("type") != "Feature":
            problems.append(f"{path}: type must be 'Feature'")
            continue
        if "properties" not in f or not isinstance(f["properties"], dict):
            problems.append(f"{path}: properties must be an object")
        if "id" in f:
            if f["id"] in seen_ids:
                problems.append(f"{path}: duplicate id {f['id']!r}")
            seen_ids.add(f["id"])
        problems += validate_geometry(f.get("geometry"), f"{path}.geometry")
    return problems
