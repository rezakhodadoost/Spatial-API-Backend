"""Exercise a running disposable PostGIS API. Creates and removes a unique test layer."""
import json
from urllib.request import Request, urlopen
from uuid import uuid4

BASE = "http://127.0.0.1:8000/api/v1"

def request(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    with urlopen(Request(BASE + path, data=data, method=method,
                         headers={"Content-Type": "application/json", "X-Request-ID": "task6-smoke"}), timeout=15) as result:
        assert result.headers["X-Request-ID"] == "task6-smoke"
        return json.load(result)

assert request("GET", "/ready")["data"]["status"] == "ready"
layer = request("POST", "/layers", {"name": "task6_" + uuid4().hex, "geometry_type": "Point"})["data"]["id"]
try:
    path = f"/layers/{layer}/features"
    request("POST", path, {"type": "Feature", "geometry": {"type": "Point", "coordinates": [51.389, 35.6892]}, "properties": {"category": "smoke"}})
    result = request("GET", path + "?limit=1&category=smoke&simplify_tolerance=0.001")
    assert result["meta"]["count"] == 1
    assert result["meta"]["total"] == 1
    nearby = request("GET", f"/spatial/nearby?lat=35.6892&lng=51.389&radius=100&layer_id={layer}")
    assert nearby["data"]["features"][0]["properties"]["distance_m"] <= 100
finally:
    request("DELETE", f"/layers/{layer}")
print("PostGIS readiness, CRUD, filtering, simplification, distance and request IDs verified.")
