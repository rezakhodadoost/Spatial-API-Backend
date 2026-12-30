"""Only run on explicit synthetic fixtures; real data statistics have separate tests."""
import os
import pytest

pytestmark = pytest.mark.skipif(os.getenv("TASK6_SYNTHETIC_RASTERS") != "1",
                               reason="Requires explicitly generated synthetic CI rasters.")

def test_synthetic_ndvi_statistics(client, ndvi_raster):
    result = client.get("/api/v1/ndvi/statistics")
    assert result.status_code == 200, result.text
    data = result.json()["data"]
    assert data["total_pixels"] == 100
    assert data["valid_pixels"] == 99 and data["nodata_pixels"] == 1
    assert data["mean"] == pytest.approx(0.5)

def test_synthetic_lst_statistics(client, lst_raster):
    result = client.get("/api/v1/lst/statistics")
    assert result.status_code == 200, result.text
    data = result.json()["data"]
    assert data["valid_pixels"] == 99 and data["nodata_pixels"] == 1
    assert data["mean"] == pytest.approx(40)

def test_synthetic_landcover_statistics(client, landcover_raster):
    result = client.get("/api/v1/landcover/statistics")
    assert result.status_code == 200, result.text
    data = result.json()["data"]
    assert data["valid_pixels"] == 99 and data["nodata_pixels"] == 1
    assert data["classes"][0]["class_code"] == 50
    assert data["classes"][0]["percentage"] == pytest.approx(100)
