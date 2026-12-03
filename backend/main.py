
from contextlib import asynccontextmanager
from backend.routers.rasters import router as rasters_router
from fastapi import FastAPI

from backend.db.pool import open_pool, close_pool
from backend.exception_handlers import register_exception_handlers

from backend.routers.health import router as health_router
from backend.routers.layers import router as layers_router
from backend.routers.features import router as features_router
from backend.routers.spatial import router as spatial_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    await open_pool()

    try:
        yield
    finally:
        await close_pool()


app = FastAPI(
    title="Spatial API (Stub)",
    version="1.0.0",
    description="Backend API for serving spatial data and GeoAI results.",
    lifespan=lifespan,
)


register_exception_handlers(app)

app.include_router(health_router)
app.include_router(layers_router)
app.include_router(features_router)
app.include_router(spatial_router)
app.include_router(rasters_router)