
from backend.services.mock_data import LAYER, FEATURE, FC


def list_features(
    layer_id: str,
    bbox: str | None = None,
    category: str | None = None,
    limit: int = 100,
    offset: int = 0,
):
    if layer_id != LAYER["id"]:
        return None

    if bbox is not None:
        try:
            vals = [float(v.strip()) for v in bbox.split(",")]

            if len(vals) != 4:
                return {
                    "error": {
                        "code": "INVALID_BBOX",
                        "message": "فرمت bbox نامعتبر است.",
                        "details": [
                            {
                                "field": "bbox",
                                "issue": "expected minLng,minLat,maxLng,maxLat",
                            }
                        ],
                    }
                }

            min_lng, min_lat, max_lng, max_lat = vals

            if not (
                -180 <= min_lng <= 180
                and -180 <= max_lng <= 180
                and -90 <= min_lat <= 90
                and -90 <= max_lat <= 90
                and min_lng <= max_lng
                and min_lat <= max_lat
            ):
                return {
                    "error": {
                        "code": "INVALID_BBOX",
                        "message": "فرمت bbox نامعتبر است.",
                        "details": [
                            {
                                "field": "bbox",
                                "issue": "expected minLng,minLat,maxLng,maxLat",
                            }
                        ],
                    }
                }

        except ValueError:
            return {
                "error": {
                    "code": "INVALID_BBOX",
                    "message": "فرمت bbox نامعتبر است.",
                    "details": [
                        {
                            "field": "bbox",
                            "issue": "expected minLng,minLat,maxLng,maxLat",
                        }
                    ],
                }
            }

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


def get_feature(layer_id: str, feature_id: str):
    if layer_id != LAYER["id"] or feature_id != FEATURE["id"]:
        return None

    return FEATURE


def create_feature(layer_id: str, body):
    if layer_id != LAYER["id"]:
        return None

    return FEATURE


def update_feature(
    layer_id: str,
    feature_id: str,
    body,
):
    if layer_id != LAYER["id"] or feature_id != FEATURE["id"]:
        return None

    return FEATURE


def delete_feature(layer_id: str, feature_id: str):
    if layer_id != LAYER["id"] or feature_id != FEATURE["id"]:
        return None

    return {
        "id": feature_id,
        "deleted": True,
    }
