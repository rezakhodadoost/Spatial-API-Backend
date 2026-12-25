"""Expose approved precomputed results through the GeoAI REST API."""
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from backend.exception_handlers import error_payload
from backend.schemas.prediction import ModelsResponse, PredictionRequest, PredictionResponse
from backend.services.prediction.catalog import CatalogUnavailable, UnknownModel, available_models, load_catalog, lookup

router = APIRouter(prefix="/api/v1", tags=["GeoAI predictions"])


def error(status, code, message):
    return JSONResponse(status_code=status, content=error_payload(code, message))


@router.get("/models", response_model=ModelsResponse, responses={400: {}, 503: {}})
def models(request: Request):
    if request.query_params:
        return error(400, "UNKNOWN_PARAMETER", "This endpoint accepts no query parameters.")
    try:
        return {"success": True, "data": available_models(load_catalog())}
    except CatalogUnavailable:
        return error(503, "PREDICTION_CATALOG_UNAVAILABLE", "Prediction catalog is not available.")


@router.post("/predict", response_model=PredictionResponse,
             responses={400: {}, 404: {}, 413: {}, 414: {}, 415: {}, 422: {}, 503: {}})
def predict(payload: PredictionRequest, request: Request):
    if request.query_params:
        return error(400, "UNKNOWN_PARAMETER", "Send request fields in JSON, not the query string.")
    try:
        result = lookup(payload, load_catalog())
    except UnknownModel:
        return error(422, "VALIDATION_ERROR", "Requested model version is not available.")
    except CatalogUnavailable:
        return error(503, "PREDICTION_CATALOG_UNAVAILABLE", "Prediction catalog is not available.")
    if result is None:
        return error(404, "PREDICTION_NOT_AVAILABLE", "No published prediction for the requested task, date and location.")
    return {"success": True, "data": result}
