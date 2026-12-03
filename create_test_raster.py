
import numpy as np
import rasterio
from rasterio.transform import from_origin

output_path = "data/processed/raster/test_landcover.tif"

data = np.random.randint(
    1,
    6,
    size=(100, 100),
    dtype=np.uint8
)

transform = from_origin(
    51.0,  # west
    36.0,  # north
    0.0001,
    0.0001
)

with rasterio.open(
    output_path,
    "w",
    driver="GTiff",
    height=100,
    width=100,
    count=1,
    dtype=data.dtype,
    crs="EPSG:4326",
    transform=transform,
    nodata=0,
) as dst:
    dst.write(data, 1)

print(f"Test GeoTIFF created: {output_path}")
