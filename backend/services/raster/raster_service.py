from pathlib import Path

import rasterio


DATA_DIR = Path("data/processed/raster")


def get_raster_metadata(filename: str) -> dict:
    """
    Read metadata of a GeoTIFF file without modifying it.
    """

    if not filename or Path(filename).name != filename:
        raise ValueError("Invalid raster filename")

    file_path = (DATA_DIR / filename).resolve()
    data_root = DATA_DIR.resolve()

    if not file_path.is_relative_to(data_root):
        raise ValueError("Access to this file is not allowed")

    if file_path.suffix.lower() not in {".tif", ".tiff"}:
        raise ValueError("Only GeoTIFF files are supported")

    if not file_path.is_file():
        raise FileNotFoundError("Raster file not found")
    with rasterio.open(file_path) as dataset:
        return {
            "filename": file_path.name,
            "width": dataset.width,
            "height": dataset.height,
            "band_count": dataset.count,
            "crs": str(dataset.crs) if dataset.crs else None,
            "bounds": {
                "left": dataset.bounds.left,
                "bottom": dataset.bounds.bottom,
                "right": dataset.bounds.right,
                "top": dataset.bounds.top,
            },
            "resolution": list(dataset.res),
            "dtype": list(dataset.dtypes),
            "nodata": dataset.nodata,
        }
    

def get_raster_file_path(filename: str) -> Path:
    """
    Return a validated path to a processed GeoTIFF file.
    """

    if not filename or Path(filename).name != filename:
        raise ValueError("Invalid raster filename")

    file_path = (DATA_DIR / filename).resolve()
    data_root = DATA_DIR.resolve()

    if not file_path.is_relative_to(data_root):
        raise ValueError("Access to this file is not allowed")

    if file_path.suffix.lower() not in {".tif", ".tiff"}:
        raise ValueError("Only GeoTIFF files are supported")

    if not file_path.is_file():
        raise FileNotFoundError("Raster file not found")

    return file_path
