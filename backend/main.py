from backend.routers.services import router as services_router
from contextlib import asynccontextmanager
from backend.routers.rasters import router as rasters_router
from fastapi import FastAPI
from backend.observability import configure_logging, RequestLoggingMiddleware
from backend.prediction_guard import PredictionRequestGuard
from backend.routers.prediction import router as prediction_router
from backend.db.pool import open_pool, close_pool
from backend.exception_handlers import register_exception_handlers
from backend.routers.neighborhoods import router as neighborhoods_router
from backend.routers.health import router as health_router
from backend.routers.layers import router as layers_router
from backend.routers.features import router as features_router
from backend.routers.spatial import router as spatial_router
from backend.routers.landcover import router as landcover_router
from backend.routers.ndvi import router as ndvi_router
from backend.routers.lst import router as lst_router
from backend.routers.context import router as context_router
@asynccontextmanager
async def lifespan(app: FastAPI):
    await open_pool()

    try:
        yield
    finally:
        await close_pool()


app = FastAPI(
    title="Spatial API",
    version="1.0.0",
    description="Backend API for serving spatial data and GeoAI results.",
    lifespan=lifespan,
)


configure_logging()
app.add_middleware(PredictionRequestGuard)
app.add_middleware(RequestLoggingMiddleware)
register_exception_handlers(app)
app.include_router(landcover_router)
app.include_router(health_router)
app.include_router(layers_router)
app.include_router(features_router)
app.include_router(services_router)
app.include_router(spatial_router)
app.include_router(rasters_router)
app.include_router(neighborhoods_router)
app.include_router(ndvi_router)
app.include_router(lst_router)
app.include_router(context_router)
app.include_router(prediction_router)

from backend.openapi_docs import install as install_openapi_docs
install_openapi_docs(app)
