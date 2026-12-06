# نمونه درخواست و پاسخ — Task 4

> این پاسخ‌ها خروجی **واقعی** API روی دیتابیس PostGIS تست با **رستر ساختگی** (`sql/sample_raster_TEST_ONLY.sql`، برچسب `TEST_FIXTURE`) هستند و داده واقعی پروژه نیستند. ساختار و رفتار نمونه‌اند؛ مقادیر نه. بازتولید: `python -m scripts.init_test_db --with-raster` سپس اجرای API.

ترتیب `bbox`: `maxLat,maxLon,minLat,minLon`. مختصات GeoJSON: `[lon, lat]`.

## نقطه — کلاس پوشش زمین

`GET /api/v1/landcover?lat=35.65&lon=51.32` → **200**

```json
{
  "success": true,
  "data": {
    "mode": "point",
    "status": "ok",
    "message": null,
    "location": {
      "lat": 35.65,
      "lon": 51.32
    },
    "landcover": {
      "class_code": 50,
      "pixel_value": 50,
      "class_name": "Built-up",
      "description": "Test legend entry",
      "color_hex": "#FA0000",
      "source_name": "TEST_FIXTURE",
      "source_date": "2021-01-01"
    },
    "source_name": "TEST_FIXTURE",
    "source_date": "2021-01-01",
    "resolution": {
      "pixel_size_x": 0.01,
      "pixel_size_y": 0.01,
      "crs": "EPSG:4326"
    }
  }
}
```

## نقطه — خارج از پوشش رستر

`GET /api/v1/landcover?lat=40.0&lon=60.0` → **200**

```json
{
  "success": true,
  "data": {
    "mode": "point",
    "status": "out_of_coverage",
    "message": "The location is outside the land-cover raster coverage.",
    "location": {
      "lat": 40.0,
      "lon": 60.0
    },
    "landcover": null,
    "source_name": null,
    "source_date": null,
    "resolution": null
  }
}
```

## نقطه — پیکسل NoData

`GET /api/v1/landcover?lat=35.605&lon=51.395` → **200**

```json
{
  "success": true,
  "data": {
    "mode": "point",
    "status": "nodata",
    "message": "The pixel at this location is NoData.",
    "location": {
      "lat": 35.605,
      "lon": 51.395
    },
    "landcover": null,
    "source_name": "TEST_FIXTURE",
    "source_date": "2021-01-01",
    "resolution": {
      "pixel_size_x": 0.01,
      "pixel_size_y": 0.01,
      "crs": "EPSG:4326"
    }
  }
}
```

## محدوده — FeatureCollection با فیلتر class و صفحه‌بندی

`GET /api/v1/landcover?bbox=35.70,51.40,35.60,51.30&class=10&limit=1&offset=0` → **200**

```json
{
  "success": true,
  "data": {
    "type": "FeatureCollection",
    "features": [
      {
        "type": "Feature",
        "id": "lc-10-88b3e07771",
        "geometry": {
          "type": "Polygon",
          "coordinates": [
            [
              [
                51.35,
                35.7
              ],
              [
                51.35,
                35.6
              ],
              [
                51.39,
                35.6
              ],
              [
                51.39,
                35.61
              ],
              [
                51.4,
                35.61
              ],
              [
                51.4,
                35.7
              ],
              [
                51.35,
                35.7
              ]
            ]
          ]
        },
        "properties": {
          "class_code": 10,
          "pixel_value": 10,
          "class_name": "Tree cover",
          "description": "Test legend entry",
          "color_hex": "#006400",
          "source_name": "TEST_FIXTURE",
          "source_date": "2021-01-01"
        }
      }
    ]
  },
  "meta": {
    "mode": "area",
    "status": "ok",
    "message": null,
    "count": 1,
    "total": 1,
    "limit": 1,
    "offset": 0,
    "bbox": {
      "max_lat": 35.7,
      "max_lon": 51.4,
      "min_lat": 35.6,
      "min_lon": 51.3
    },
    "class_code": 10,
    "date_from": null,
    "date_to": null
  }
}
```

## محدوده — بدون نتیجه برای class در این bbox

`GET /api/v1/landcover?bbox=35.70,51.34,35.60,51.30&class=10` → **200**

```json
{
  "success": true,
  "data": {
    "type": "FeatureCollection",
    "features": []
  },
  "meta": {
    "mode": "area",
    "status": "no_features",
    "message": "No land-cover pixels matched the filters inside this bbox.",
    "count": 0,
    "total": 0,
    "limit": 100,
    "offset": 0,
    "bbox": {
      "max_lat": 35.7,
      "max_lon": 51.34,
      "min_lat": 35.6,
      "min_lon": 51.3
    },
    "class_code": 10,
    "date_from": null,
    "date_to": null
  }
}
```

## جدول کلاس‌ها

`GET /api/v1/landcover/classes` → **200**

```json
{
  "success": true,
  "data": [
    {
      "class_code": 10,
      "pixel_value": 10,
      "class_name": "Tree cover",
      "description": "Test legend entry",
      "color_hex": "#006400",
      "source_name": "TEST_FIXTURE",
      "source_date": null
    },
    {
      "class_code": 50,
      "pixel_value": 50,
      "class_name": "Built-up",
      "description": "Test legend entry",
      "color_hex": "#FA0000",
      "source_name": "TEST_FIXTURE",
      "source_date": null
    }
  ]
}
```

## NDVI نقطه‌ای

`GET /api/v1/ndvi?lat=35.655&lon=51.355&date=2025-06-01` → **200**

```json
{
  "success": true,
  "data": {
    "index": "ndvi",
    "mode": "point",
    "status": "ok",
    "message": null,
    "location": {
      "lat": 35.655,
      "lon": 51.355
    },
    "bbox": null,
    "value": 0.48,
    "statistics": null,
    "unit": "dimensionless",
    "original_unit": null,
    "original_value": null,
    "valid_range": [
      -1.0,
      1.0
    ],
    "observation_date": "2025-06-01",
    "sources": [
      "TEST_FIXTURE"
    ],
    "resolution": {
      "pixel_size_x": 0.01,
      "pixel_size_y": 0.01,
      "crs": "EPSG:4326"
    }
  }
}
```

## NDVI پیکسل نامعتبر (خارج از ‎[-1,1]‎)

`GET /api/v1/ndvi?lat=35.695&lon=51.305&date=2025-06-01` → **200**

```json
{
  "success": true,
  "data": {
    "index": "ndvi",
    "mode": "point",
    "status": "invalid_value",
    "message": "The pixel value is outside the physically valid range and was rejected.",
    "location": {
      "lat": 35.695,
      "lon": 51.305
    },
    "bbox": null,
    "value": null,
    "statistics": null,
    "unit": "dimensionless",
    "original_unit": null,
    "original_value": null,
    "valid_range": [
      -1.0,
      1.0
    ],
    "observation_date": "2025-06-01",
    "sources": [
      "TEST_FIXTURE"
    ],
    "resolution": {
      "pixel_size_x": 0.01,
      "pixel_size_y": 0.01,
      "crs": "EPSG:4326"
    }
  }
}
```

## NDVI پیکسل NoData

`GET /api/v1/ndvi?lat=35.695&lon=51.315&date=2025-06-01` → **200**

```json
{
  "success": true,
  "data": {
    "index": "ndvi",
    "mode": "point",
    "status": "nodata",
    "message": "The pixel(s) at this location are NoData (for example cloud-masked).",
    "location": {
      "lat": 35.695,
      "lon": 51.315
    },
    "bbox": null,
    "value": null,
    "statistics": null,
    "unit": "dimensionless",
    "original_unit": null,
    "original_value": null,
    "valid_range": [
      -1.0,
      1.0
    ],
    "observation_date": "2025-06-01",
    "sources": [
      "TEST_FIXTURE"
    ],
    "resolution": {
      "pixel_size_x": 0.01,
      "pixel_size_y": 0.01,
      "crs": "EPSG:4326"
    }
  }
}
```

## NDVI آمار محدوده

`GET /api/v1/ndvi?bbox=35.70,51.40,35.60,51.30&date=2025-06-01` → **200**

```json
{
  "success": true,
  "data": {
    "index": "ndvi",
    "mode": "area",
    "status": "ok",
    "message": null,
    "location": null,
    "bbox": {
      "max_lat": 35.7,
      "max_lon": 51.4,
      "min_lat": 35.6,
      "min_lon": 51.3
    },
    "value": null,
    "statistics": {
      "mean": 0.4465,
      "min": 0.08,
      "max": 0.8,
      "valid_pixel_count": 98
    },
    "unit": "dimensionless",
    "original_unit": null,
    "original_value": null,
    "valid_range": [
      -1.0,
      1.0
    ],
    "observation_date": "2025-06-01",
    "sources": [
      "TEST_FIXTURE"
    ],
    "resolution": null
  }
}
```

## LST نقطه‌ای (ذخیره‌شده به کلوین، خروجی سلسیوس)

`GET /api/v1/lst?lat=35.655&lon=51.355&date=2025-06-01` → **200**

```json
{
  "success": true,
  "data": {
    "index": "lst",
    "mode": "point",
    "status": "ok",
    "message": null,
    "location": {
      "lat": 35.655,
      "lon": 51.355
    },
    "bbox": null,
    "value": 28.85,
    "statistics": null,
    "unit": "degC",
    "original_unit": "K",
    "original_value": 302.0,
    "valid_range": [
      -90.0,
      90.0
    ],
    "observation_date": "2025-06-01",
    "sources": [
      "TEST_FIXTURE"
    ],
    "resolution": {
      "pixel_size_x": 0.01,
      "pixel_size_y": 0.01,
      "crs": "EPSG:4326"
    }
  }
}
```

## LST آمار محدوده

`GET /api/v1/lst?bbox=35.70,51.40,35.60,51.30&date=2025-08-01` → **200**

```json
{
  "success": true,
  "data": {
    "index": "lst",
    "mode": "area",
    "status": "ok",
    "message": null,
    "location": null,
    "bbox": {
      "max_lat": 35.7,
      "max_lon": 51.4,
      "min_lat": 35.6,
      "min_lon": 51.3
    },
    "value": null,
    "statistics": {
      "mean": 25.5,
      "min": 21.0,
      "max": 30.0,
      "valid_pixel_count": 100
    },
    "unit": "degC",
    "original_unit": "C",
    "original_value": null,
    "valid_range": [
      -90.0,
      90.0
    ],
    "observation_date": "2025-08-01",
    "sources": [
      "TEST_FIXTURE"
    ],
    "resolution": null
  }
}
```

## خطا — bbox نامعتبر

`GET /api/v1/landcover?bbox=1,2,3` → **400**

```json
{
  "success": false,
  "error": {
    "code": "INVALID_BBOX",
    "message": "bbox format is invalid.",
    "details": [
      {
        "field": "bbox",
        "issue": "expected maxLat,maxLon,minLat,minLon"
      }
    ]
  }
}
```

## خطا — bbox بزرگ

`GET /api/v1/landcover?bbox=37,52,35,50` → **400**

```json
{
  "success": false,
  "error": {
    "code": "BBOX_TOO_LARGE",
    "message": "bbox is too large for this endpoint.",
    "details": [
      {
        "field": "bbox",
        "issue": "area must not exceed 0.25 square degrees"
      }
    ]
  }
}
```

## خطا — پارامتر ناقص

`GET /api/v1/landcover?lat=35.6` → **422**

```json
{
  "success": false,
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Request parameters are invalid.",
    "details": [
      {
        "field": "lon",
        "issue": "is required together with lat/lon"
      }
    ]
  }
}
```

## خطا — limit نامعتبر

`GET /api/v1/landcover?bbox=35.70,51.40,35.60,51.30&limit=0` → **422**

```json
{
  "success": false,
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Request parameters are invalid.",
    "details": [
      {
        "field": "limit",
        "issue": "Input should be greater than or equal to 1"
      }
    ]
  }
}
```

## خطا — کلاس تعریف‌نشده

`GET /api/v1/landcover?bbox=35.70,51.40,35.60,51.30&class=999` → **422**

```json
{
  "success": false,
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Request parameters are invalid.",
    "details": [
      {
        "field": "class",
        "issue": "class code 999 is not defined in the classification table"
      }
    ]
  }
}
```

## خطا — تاریخ نامعتبر

`GET /api/v1/ndvi?lat=35.6&lon=51.3&date=2025-13-01` → **422**

```json
{
  "success": false,
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Request parameters are invalid.",
    "details": [
      {
        "field": "date",
        "issue": "is not a valid calendar date"
      }
    ]
  }
}
```
