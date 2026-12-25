"""Generate tiny synthetic CI fixtures; never substitute for actual Tehran data."""
import argparse
from pathlib import Path

import numpy as np
import rasterio
from rasterio.transform import from_origin
from pyproj import Transformer


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    lon, lat = 51.389, 35.6892
    x, y = Transformer.from_crs("EPSG:4326", "EPSG:32639", always_xy=True).transform(lon, lat)
    cases = [
        ("tehran_ndvi_2021-09-14.tif", 0.5, 10, x, y, "EPSG:32639", -9999, "float32"),
        ("tehran_lst_2021-09-13.tif", 40, 30, x, y, "EPSG:32639", -9999, "float32"),
        ("tehran_landcover_2021.tif", 50, 0.0001, lon, lat, "EPSG:4326", 0, "uint8"),
    ]
    for name, value, resolution, cx, cy, crs, nodata, dtype in cases:
        target = args.output / name
        if target.exists():
            raise FileExistsError(f"Refusing to overwrite {target}")
        data = np.full((10, 10), value, dtype=dtype)
        data[0, 0] = nodata
        with rasterio.open(target, "w", driver="GTiff", width=10, height=10, count=1,
                           dtype=dtype, nodata=nodata, crs=crs,
                           transform=from_origin(cx - 5 * resolution, cy + 5 * resolution, resolution, resolution)) as dst:
            dst.write(data, 1)
    print("Created three synthetic 10x10 fixtures.")


if __name__ == "__main__":
    main()
