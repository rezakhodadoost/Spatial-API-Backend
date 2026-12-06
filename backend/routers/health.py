
from datetime import datetime, timezone

from fastapi import APIRouter

from backend.schemas.models import Health, Success


router = APIRouter(
    prefix="/api/v1",
    tags=["Health"],
)


@router.get("/health", response_model=Success[Health])
def health():
    return {
        "data": {
            "status": "ok",
            "database": "not_configured",
            "version": "1.0.0",
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
    }
