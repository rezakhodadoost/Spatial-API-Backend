
from backend.services.mock_data import LAYER, FEATURE, FC


def nearby(
    lat: float,
    lng: float,
    radius: float,
    layer_id: str | None = None,
    category: str | None = None,
    limit: int = 50,
    offset: int = 0,
):
    if layer_id is not None and layer_id != LAYER["id"]:
        return None

    item = (
        FEATURE
        if category is None
        or category == FEATURE["properties"]["category"]
        else None
    )

    items = [item] if item and offset == 0 else []

    return {
        "data": {
            "type": "FeatureCollection",
            "features": items,
        },
        "meta": {
            "count": len(items),
            "total": 1 if item else 0,
            "limit": limit,
            "offset": offset,
        },
    }


def nearest(
    lat: float,
    lng: float,
    layer_id: str | None = None,
    k: int = 1,
):
    if layer_id is not None and layer_id != LAYER["id"]:
        return None

    return {
        "data": FC,
        "meta": {
            "count": 1,
        },
    }


def within(body):
    if body.layer_id is not None and body.layer_id != LAYER["id"]:
        return None

    items = (
        FC["features"][:body.limit]
        if body.offset == 0
        else []
    )

    return {
        "data": {
            "type": "FeatureCollection",
            "features": items,
        },
        "meta": {
            "count": len(items),
            "total": 1,
            "limit": body.limit,
            "offset": body.offset,
        },
    }


def intersects(body):
    if body.layer_id is not None and body.layer_id != LAYER["id"]:
        return None

    items = (
        FC["features"][:body.limit]
        if body.offset == 0
        else []
    )

    return {
        "data": {
            "type": "FeatureCollection",
            "features": items,
        },
        "meta": {
            "count": len(items),
            "total": 1,
            "limit": body.limit,
            "offset": body.offset,
        },
    }


def distance(
    from_lat: float,
    from_lng: float,
    to_lat: float,
    to_lng: float,
):
    return {
        "data": {
            "distance_m": 1234.5,
            "distance_km": 1.235,
            "method": "geography",
        }
    }


def buffer(body):
    return {
        "data": {
            "type": "Feature",
            "geometry": {
                "type": "Polygon",
                "coordinates": [[
                    [51.38, 35.68],
                    [51.40, 35.68],
                    [51.40, 35.70],
                    [51.38, 35.70],
                    [51.38, 35.68],
                ]],
            },
            "properties": {
                "distance_m": body.distance,
                "area_m2": 3141592.65,
            },
        }
    }
