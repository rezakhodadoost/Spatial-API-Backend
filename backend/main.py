from fastapi import FastAPI

from backend.exception_handlers import register_exception_handlers

from backend.routers.health import router as health_router
from backend.routers.layers import router as layers_router
from backend.routers.features import router as features_router
from backend.routers.spatial import router as spatial_router
from backend.routers.landcover import router as landcover_router
from backend.routers.environment import router as environment_router


app = FastAPI(
    title="Spatial API (Stub)",
    version="1.0.0",
    description="Backend API for serving spatial data and GeoAI results.",
)


# Register global exception handlers
register_exception_handlers(app)


# Register API routers
app.include_router(health_router)
app.include_router(layers_router)
app.include_router(features_router)
app.include_router(spatial_router)
app.include_router(landcover_router)
app.include_router(environment_router)
