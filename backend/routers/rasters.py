from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from backend.services.raster.raster_service import (
    get_raster_metadata,
    get_raster_file_path,
)


router = APIRouter(
    prefix="/api/v1/rasters",
    tags=["Raster"],
)


@router.get("/{filename}/metadata")
async def raster_metadata(filename: str):
    try:
        metadata = get_raster_metadata(filename)

        return {
            "success": True,
            "data": metadata,
            "meta": None,
        }

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )

    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="Raster file not found",
        )
    

@router.get("/{filename}/download")
async def download_raster(filename: str):
    try:
        file_path = get_raster_file_path(filename)

        return FileResponse(
            path=file_path,
            media_type="image/tiff",
            filename=file_path.name,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )

    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="Raster file not found",
        )
