from backend.services.raster.cache import raster_statistics_cache

from pathlib import Path

import numpy as np
import rasterio
from pyproj import Transformer


RASTER_PATH = Path(
    "data/processed/raster/tehran_ndvi_2021-09-14.tif"
)

RASTER_DATE = "2021-09-14"
RASTER_CRS = "EPSG:32639"

# API coordinates are WGS84 (longitude, latitude).
COORDINATE_TRANSFORMER = Transformer.from_crs(
    "EPSG:4326",
    RASTER_CRS,
    always_xy=True,
)


def get_ndvi_raster_path() -> Path:
    """Validate and return the processed NDVI raster path."""

    path = RASTER_PATH.resolve()
    allowed_dir = Path("data/processed/raster").resolve()

    if not path.is_relative_to(allowed_dir):
        raise ValueError("Invalid NDVI raster path.")

    if not path.is_file():
        raise FileNotFoundError("NDVI raster file was not found.")

    return path


def get_ndvi_at_point(lon: float, lat: float) -> dict:
    """Return NDVI value at a geographic coordinate."""

    if not -180 <= lon <= 180:
        raise ValueError("Longitude must be between -180 and 180.")

    if not -90 <= lat <= 90:
        raise ValueError("Latitude must be between -90 and 90.")

    x, y = COORDINATE_TRANSFORMER.transform(lon, lat)

    path = get_ndvi_raster_path()

    with rasterio.open(path) as src:
        if not (
            src.bounds.left <= x <= src.bounds.right
            and src.bounds.bottom <= y <= src.bounds.top
        ):
            raise ValueError(
                "Coordinate is outside the NDVI raster bounds."
            )

        row, col = src.index(x, y)

        if not (0 <= row < src.height and 0 <= col < src.width):
            raise ValueError(
                "Coordinate is outside the NDVI raster."
            )

        value = float(src.read(1, window=((row, row + 1), (col, col + 1)))[0, 0])

        if value == src.nodata:
            ndvi_value = None
            status = "nodata"
        else:
            ndvi_value = round(value, 6)
            status = "valid"

    return {
        "longitude": lon,
        "latitude": lat,
        "ndvi": ndvi_value,
        "status": status,
        "date": RASTER_DATE,
        "crs": RASTER_CRS,
    }


@raster_statistics_cache(lambda: get_ndvi_raster_path())
def get_ndvi_statistics() -> dict:
    """Calculate statistics for valid NDVI pixels."""

    path = get_ndvi_raster_path()

    with rasterio.open(path) as src:
        data = src.read(1, masked=True)

        values = data.compressed().astype(np.float64)

        if values.size == 0:
            raise ValueError("NDVI raster contains no valid pixels.")

        total_pixels = int(src.width * src.height)
        valid_pixels = int(values.size)
        nodata_pixels = total_pixels - valid_pixels

        return {
            "date": RASTER_DATE,
            "crs": RASTER_CRS,
            "resolution_m": float(src.res[0]),
            "total_pixels": total_pixels,
            "valid_pixels": valid_pixels,
            "nodata_pixels": nodata_pixels,
            "valid_percentage": round(
                valid_pixels / total_pixels * 100, 2
            ),
            "minimum": round(float(values.min()), 6),
            "maximum": round(float(values.max()), 6),
            "mean": round(float(values.mean()), 6),
            "standard_deviation": round(
                float(values.std()), 6
            ),
            "negative_pixels": int(np.count_nonzero(values < 0)),
            "zero_pixels": int(np.count_nonzero(values == 0)),
            "positive_pixels": int(np.count_nonzero(values > 0)),
        }
