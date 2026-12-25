from backend.services.raster.cache import raster_statistics_cache

from pathlib import Path
from pyproj import Geod
import rasterio
from rasterio.transform import rowcol


RASTER_PATH = Path("data/processed/raster/tehran_landcover_2021.tif")

LANDCOVER_CLASSES = {
    10: "Tree cover",
    20: "Shrubland",
    30: "Grassland",
    40: "Cropland",
    50: "Built-up",
    60: "Bare or sparse vegetation",
    70: "Snow and ice",
    80: "Permanent water bodies",
    90: "Herbaceous wetland",
    95: "Mangroves",
    100: "Moss and lichen",
}
GEOD = Geod(ellps="WGS84")


def calculate_pixel_area_km2(
    transform,
    row: int,
) -> float:
    """Calculate the geodesic area of one raster pixel in km²."""

    lon1, lat1 = transform * (0, row)
    lon2, lat2 = transform * (1, row)
    lon3, lat3 = transform * (1, row + 1)
    lon4, lat4 = transform * (0, row + 1)

    area, _ = GEOD.polygon_area_perimeter(
        [lon1, lon2, lon3, lon4],
        [lat1, lat2, lat3, lat4],
    )

    return abs(area) / 1_000_000

def get_landcover_raster_path() -> Path:
    """Return the validated Landcover raster path."""

    path = RASTER_PATH.resolve()
    data_root = Path("data/processed/raster").resolve()

    if not path.is_relative_to(data_root):
        raise ValueError("Access to this raster is not allowed")

    if not path.is_file():
        raise FileNotFoundError("Landcover raster not found")

    return path


def get_landcover_at_point(lon: float, lat: float) -> dict:
    """Return the land-cover class at a geographic coordinate."""

    if not -180 <= lon <= 180 or not -90 <= lat <= 90:
        raise ValueError("Invalid longitude or latitude")

    path = get_landcover_raster_path()

    with rasterio.open(path) as dataset:
        if dataset.crs is None:
            raise ValueError("Raster CRS is missing")

        if not (
            dataset.bounds.left <= lon <= dataset.bounds.right
            and dataset.bounds.bottom <= lat <= dataset.bounds.top
        ):
            raise ValueError("Point is outside the raster bounds")

        row, col = rowcol(dataset.transform, lon, lat)

        if not (0 <= row < dataset.height and 0 <= col < dataset.width):
            raise ValueError("Point is outside the raster")

        value = int(dataset.read(1)[row, col])

        if value == dataset.nodata or value == 0:
            return {
                "longitude": lon,
                "latitude": lat,
                "class_code": None,
                "class_name": None,
                "is_nodata": True,
            }

        return {
            "longitude": lon,
            "latitude": lat,
            "class_code": value,
            "class_name": LANDCOVER_CLASSES.get(value, "Unknown"),
            "is_nodata": False,
        }



@raster_statistics_cache(lambda: get_landcover_raster_path())
def get_landcover_statistics() -> dict:
    """Calculate pixel counts, percentages and geodesic areas."""

    path = get_landcover_raster_path()

    with rasterio.open(path) as dataset:
        band = dataset.read(1)
        nodata = dataset.nodata

        valid = band != nodata if nodata is not None else band != 0
        valid_count = int(valid.sum())

        if valid_count == 0:
            raise ValueError("No valid land-cover pixels found")

        class_counts = {}
        class_areas = {}

        for code in LANDCOVER_CLASSES:
            class_counts[code] = 0
            class_areas[code] = 0.0

        for row in range(dataset.height):
            row_data = band[row]
            row_valid = valid[row]

            pixel_area = calculate_pixel_area_km2(
                dataset.transform,
                row,
            )

            for code in LANDCOVER_CLASSES:
                count = int(((row_data == code) & row_valid).sum())

                if count:
                    class_counts[code] += count
                    class_areas[code] += count * pixel_area

        results = []

        for code, name in LANDCOVER_CLASSES.items():
            count = class_counts[code]

            if count == 0:
                continue

            results.append({
                "class_code": code,
                "class_name": name,
                "pixel_count": count,
                "percentage": round(count / valid_count * 100, 2),
                "area_km2": round(class_areas[code], 4),
            })

        return {
            "filename": path.name,
            "total_pixels": int(band.size),
            "valid_pixels": valid_count,
            "nodata_pixels": int(band.size - valid_count),
            "total_area_km2": round(sum(class_areas.values()), 4),
            "classes": results,
        }
