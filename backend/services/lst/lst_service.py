from backend.services.raster.cache import raster_statistics_cache

from pathlib import Path

import numpy as np
import rasterio
from pyproj import Transformer


RASTER_PATH = Path(
    "data/processed/raster/tehran_lst_2021-09-13.tif"
)

RASTER_DATE = "2021-09-13"
RASTER_CRS = "EPSG:32639"
RASTER_NODATA = -9999.0
RASTER_UNIT = "Celsius"

# API coordinates are WGS84 (longitude, latitude).
COORDINATE_TRANSFORMER = Transformer.from_crs(
    "EPSG:4326",
    RASTER_CRS,
    always_xy=True,
)


def get_lst_raster_path() -> Path:
    """Validate and return the processed LST raster path."""

    path = RASTER_PATH.resolve()
    allowed_dir = Path("data/processed/raster").resolve()

    if not path.is_relative_to(allowed_dir):
        raise ValueError("Invalid LST raster path.")

    if not path.is_file():
        raise FileNotFoundError("LST raster file was not found.")

    return path


def get_lst_at_point(lon: float, lat: float) -> dict:
    """Return Land Surface Temperature at a geographic coordinate."""

    if not -180 <= lon <= 180:
        raise ValueError("Longitude must be between -180 and 180.")

    if not -90 <= lat <= 90:
        raise ValueError("Latitude must be between -90 and 90.")

    x, y = COORDINATE_TRANSFORMER.transform(lon, lat)

    path = get_lst_raster_path()

    with rasterio.open(path) as src:
        if not (
            src.bounds.left <= x <= src.bounds.right
            and src.bounds.bottom <= y <= src.bounds.top
        ):
            raise ValueError(
                "Coordinate is outside the LST raster bounds."
            )

        row, col = src.index(x, y)

        if not (0 <= row < src.height and 0 <= col < src.width):
            raise ValueError(
                "Coordinate is outside the LST raster."
            )

        value = float(
            src.read(
                1,
                window=((row, row + 1), (col, col + 1))
            )[0, 0]
        )

        if value == src.nodata:
            lst_value = None
            status = "nodata"
        else:
            lst_value = round(value, 2)
            status = "valid"

    return {
        "longitude": lon,
        "latitude": lat,
        "lst": lst_value,
        "unit": RASTER_UNIT,
        "status": status,
        "date": RASTER_DATE,
        "crs": RASTER_CRS,
    }


@raster_statistics_cache(lambda: get_lst_raster_path())
def get_lst_statistics() -> dict:
    """Calculate statistics for valid LST pixels."""

    path = get_lst_raster_path()

    with rasterio.open(path) as src:
        data = src.read(1, masked=True)
        values = data.compressed().astype(np.float64)

        if values.size == 0:
            raise ValueError("LST raster contains no valid pixels.")

        total_pixels = int(src.width * src.height)
        valid_pixels = int(values.size)
        nodata_pixels = total_pixels - valid_pixels

        return {
            "date": RASTER_DATE,
            "crs": RASTER_CRS,
            "unit": RASTER_UNIT,
            "resolution_m": float(src.res[0]),
            "total_pixels": total_pixels,
            "valid_pixels": valid_pixels,
            "nodata_pixels": nodata_pixels,
            "valid_percentage": round(
                valid_pixels / total_pixels * 100, 2
            ),
            "minimum": round(float(values.min()), 2),
            "maximum": round(float(values.max()), 2),
            "mean": round(float(values.mean()), 2),
            "standard_deviation": round(
                float(values.std()), 2
            ),
        }
