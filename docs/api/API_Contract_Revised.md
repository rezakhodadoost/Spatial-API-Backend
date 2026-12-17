# API Contract — Spatial API

**نسخه سند:** 1.0 (Draft)
**مسئولان:** پرنیان پیمانی، مسعود شقاقی
**وضعیت:** طراحی قرارداد (بدون پیاده‌سازی)

> فرض‌های طراحی (در صورت تفاوت با نیاز پروژه، در جلسه هماهنگی اصلاح شود):
> - Base URL: `/api/v1`
> - فرمت تبادل داده: `application/json` (داده‌های مکانی به‌صورت GeoJSON، RFC 7946)
> - سیستم مختصات: WGS84 (`EPSG:4326`)، ترتیب مختصات: `[longitude, latitude]`
> - واحد فاصله: متر
> - Pagination با `limit` و `offset`
> - احراز هویت در این فاز در نظر گرفته نشده است (در صورت نیاز: Header `Authorization: Bearer <token>` و کدهای 401/403)

---

## 0. ساختار استاندارد پاسخ‌ها

### 0.1 پاسخ موفق (Success)

```json
{
  "success": true,
  "data": { },
  "meta": {
    "count": 10,
    "total": 120,
    "limit": 10,
    "offset": 0
  }
}
```

- `data`: بسته به Endpoint می‌تواند Object، آرایه یا `GeoJSON FeatureCollection` باشد.
- `meta`: اختیاری؛ فقط برای پاسخ‌های لیستی.

### 0.2 پاسخ خطا (Error)

```json
{
  "success": false,
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "پیام قابل‌خواندن برای خطا",
    "details": [
      { "field": "lat", "issue": "must be between -90 and 90" }
    ]
  }
}
```

### 0.3 ساختار داده‌های مکانی

**Feature:**

```json
{
  "type": "Feature",
  "id": "f_1001",
  "geometry": { "type": "Point", "coordinates": [51.3890, 35.6892] },
  "properties": {
    "layer_id": "l_01",
    "name": "نمونه",
    "category": "hospital",
    "created_at": "2025-01-01T10:00:00Z",
    "updated_at": "2025-01-01T10:00:00Z"
  }
}
```

**FeatureCollection:**

```json
{
  "type": "FeatureCollection",
  "features": [ { "type": "Feature", "...": "..." } ]
}
```

**انواع Geometry مجاز:** `Point`, `LineString`, `Polygon`, `MultiPoint`, `MultiLineString`, `MultiPolygon`

---

## 1. جدول Endpoint ها

| # | نام | متد | مسیر | توضیح |
|---|-----|-----|------|-------|
| 1 | Health Check | GET | `/api/v1/health` | بررسی سلامت سرویس و اتصال دیتابیس |
| 2 | List Layers | GET | `/api/v1/layers` | دریافت لیست لایه‌ها |
| 3 | Get Layer | GET | `/api/v1/layers/{layer_id}` | دریافت جزئیات یک لایه |
| 4 | Create Layer | POST | `/api/v1/layers` | ایجاد لایه جدید |
| 5 | Delete Layer | DELETE | `/api/v1/layers/{layer_id}` | حذف لایه و Feature های آن |
| 6 | List Features | GET | `/api/v1/layers/{layer_id}/features` | لیست Feature های لایه (با فیلتر BBox و صفحه‌بندی) |
| 7 | Get Feature | GET | `/api/v1/layers/{layer_id}/features/{feature_id}` | دریافت یک Feature |
| 8 | Create Feature | POST | `/api/v1/layers/{layer_id}/features` | افزودن Feature جدید |
| 9 | Update Feature | PUT | `/api/v1/layers/{layer_id}/features/{feature_id}` | ویرایش Feature |
| 10 | Delete Feature | DELETE | `/api/v1/layers/{layer_id}/features/{feature_id}` | حذف Feature |
| 11 | Nearby Search | GET | `/api/v1/spatial/nearby` | جستجوی Feature ها در شعاع مشخص از یک نقطه |
| 12 | Nearest Feature | GET | `/api/v1/spatial/nearest` | نزدیک‌ترین N Feature به یک نقطه |
| 13 | Within Polygon | POST | `/api/v1/spatial/within` | Feature های داخل یک Polygon |
| 14 | Intersects | POST | `/api/v1/spatial/intersects` | Feature هایی که با یک Geometry تقاطع دارند |
| 15 | Distance | GET | `/api/v1/spatial/distance` | فاصله بین دو نقطه |
| 16 | Buffer | POST | `/api/v1/spatial/buffer` | ساخت Buffer حول یک Geometry |

---

## 2. جدول Input

> **محل (In):** `path` = Path Parameter، `query` = Query Parameter، `body` = Request Body

### 2.1 Health Check — `GET /api/v1/health`

| پارامتر | In | نوع | اجباری | محدودیت / توضیح |
|---------|----|-----|--------|-----------------|
| — | — | — | — | ورودی ندارد |

### 2.2 List Layers — `GET /api/v1/layers`

| پارامتر | In | نوع | اجباری | محدودیت / توضیح |
|---------|----|-----|--------|-----------------|
| `limit` | query | integer | اختیاری | 1 تا 100، پیش‌فرض 20 |
| `offset` | query | integer | اختیاری | ≥ 0، پیش‌فرض 0 |
| `geometry_type` | query | string | اختیاری | یکی از: Point, LineString, Polygon, Mixed |

### 2.3 Get Layer — `GET /api/v1/layers/{layer_id}`

| پارامتر | In | نوع | اجباری | محدودیت / توضیح |
|---------|----|-----|--------|-----------------|
| `layer_id` | path | string | **اجباری** | شناسه لایه |

### 2.4 Create Layer — `POST /api/v1/layers`

| پارامتر | In | نوع | اجباری | محدودیت / توضیح |
|---------|----|-----|--------|-----------------|
| `name` | body | string | **اجباری** | 1 تا 100 کاراکتر، یکتا |
| `description` | body | string | اختیاری | حداکثر 500 کاراکتر |
| `geometry_type` | body | string | **اجباری** | Point / LineString / Polygon / Mixed |
| `srid` | body | integer | اختیاری | پیش‌فرض 4326 (فقط 4326 پشتیبانی می‌شود) |

### 2.5 Delete Layer — `DELETE /api/v1/layers/{layer_id}`

| پارامتر | In | نوع | اجباری | محدودیت / توضیح |
|---------|----|-----|--------|-----------------|
| `layer_id` | path | string | **اجباری** | شناسه لایه |

**رفتار حذف:** حذف Layer به‌صورت Cascade انجام می‌شود؛ تمام Featureهای وابسته نیز حذف می‌شوند. تعداد Featureهای حذف‌شده در پاسخ گزارش می‌شود. این عملیات باید در یک تراکنش انجام شود.

### 2.6 List Features - `GET /api/v1/layers/{layer_id}/features`

| Parameter | In | Type | Required | Description |
|---------|----|-----|--------|-----------------|
| `layer_id` | path | integer | Yes | Positive layer identifier |
| `bbox` | query | string | No | `minLng,minLat,maxLng,maxLat`; valid WGS84 coordinates |
| `category` | query | string | No | Filter by `properties.category` |
| `class` | query | string | No | Filter by `properties.fclass` |
| `date` | query | date | No | Filter by layer source date (`YYYY-MM-DD`) |
| `limit` | query | integer | No | 1 to 1000; default 100 |
| `offset` | query | integer | No | Minimum 0; default 0 |

### 2.7 Get Feature — `GET /api/v1/layers/{layer_id}/features/{feature_id}`

| پارامتر | In | نوع | اجباری | محدودیت / توضیح |
|---------|----|-----|--------|-----------------|
| `layer_id` | path | string | **اجباری** | شناسه لایه |
| `feature_id` | path | string | **اجباری** | شناسه Feature |

### 2.8 Create Feature — `POST /api/v1/layers/{layer_id}/features`

| پارامتر | In | نوع | اجباری | محدودیت / توضیح |
|---------|----|-----|--------|-----------------|
| `layer_id` | path | string | **اجباری** | شناسه لایه |
| `type` | body | string | **اجباری** | مقدار ثابت `"Feature"` |
| `geometry` | body | GeoJSON Geometry | **اجباری** | نوع باید با `geometry_type` لایه سازگار باشد؛ Lng در [-180,180] و Lat در [-90,90]؛ Polygon باید بسته و معتبر باشد |
| `properties` | body | object | اختیاری | JSON آزاد؛ حداکثر 10KB |
| `properties.name` | body | string | اختیاری | حداکثر 200 کاراکتر |
| `properties.category` | body | string | اختیاری | حداکثر 50 کاراکتر |

### 2.9 Update Feature — `PUT /api/v1/layers/{layer_id}/features/{feature_id}`

| پارامتر | In | نوع | اجباری | محدودیت / توضیح |
|---------|----|-----|--------|-----------------|
| `layer_id` | path | string | **اجباری** | شناسه لایه |
| `feature_id` | path | string | **اجباری** | شناسه Feature |
| `geometry` | body | GeoJSON Geometry | اختیاری | همان محدودیت‌های Create |
| `properties` | body | object | اختیاری | در صورت ارسال، جایگزین کامل properties قبلی می‌شود؛ در صورت عدم ارسال حفظ می‌شود |

> حداقل یکی از `geometry` یا `properties` باید ارسال شود. اگر فقط `geometry` ارسال شود، `properties` قبلی حفظ می‌شود؛ اگر فقط `properties` ارسال شود، `geometry` قبلی حفظ می‌شود. ارسال مقدار `null` برای حذف فیلدها در این نسخه پشتیبانی نمی‌شود.

### 2.10 Delete Feature — `DELETE /api/v1/layers/{layer_id}/features/{feature_id}`

| پارامتر | In | نوع | اجباری | محدودیت / توضیح |
|---------|----|-----|--------|-----------------|
| `layer_id` | path | string | **اجباری** | شناسه لایه |
| `feature_id` | path | string | **اجباری** | شناسه Feature |

### 2.11 Nearby Search — `GET /api/v1/spatial/nearby`

| پارامتر | In | نوع | اجباری | محدودیت / توضیح |
|---------|----|-----|--------|-----------------|
| `lat` | query | float | **اجباری** | -90 تا 90 |
| `lng` | query | float | **اجباری** | -180 تا 180 |
| `radius` | query | float | **اجباری** | متر؛ >0 و ≤ 50000 |
| `layer_id` | query | string | اختیاری | محدود‌کردن جستجو به یک لایه |
| `category` | query | string | اختیاری | فیلتر دسته‌بندی |
| `limit` | query | integer | اختیاری | 1 تا 500، پیش‌فرض 50 |
| `offset` | query | integer | اختیاری | ≥ 0، پیش‌فرض 0 |

### 2.12 Nearest Feature — `GET /api/v1/spatial/nearest`

| پارامتر | In | نوع | اجباری | محدودیت / توضیح |
|---------|----|-----|--------|-----------------|
| `lat` | query | float | **اجباری** | -90 تا 90 |
| `lng` | query | float | **اجباری** | -180 تا 180 |
| `layer_id` | query | string | اختیاری | محدودسازی به یک لایه |
| `k` | query | integer | اختیاری | تعداد نتایج، 1 تا 50، پیش‌فرض 1 |

### 2.13 Within Polygon — `POST /api/v1/spatial/within`

| پارامتر | In | نوع | اجباری | محدودیت / توضیح |
|---------|----|-----|--------|-----------------|
| `geometry` | body | GeoJSON Polygon / MultiPolygon | **اجباری** | معتبر و بسته؛ حداکثر 1000 رأس |
| `layer_id` | body | string | اختیاری | محدودسازی به یک لایه |
| `limit` | body | integer | اختیاری | 1 تا 1000، پیش‌فرض 100 |
| `offset` | body | integer | اختیاری | ≥ 0، پیش‌فرض 0 |

### 2.14 Intersects — `POST /api/v1/spatial/intersects`

| پارامتر | In | نوع | اجباری | محدودیت / توضیح |
|---------|----|-----|--------|-----------------|
| `geometry` | body | GeoJSON Geometry | **اجباری** | هر نوع Geometry معتبر |
| `layer_id` | body | string | اختیاری | محدودسازی به یک لایه |
| `limit` | body | integer | اختیاری | 1 تا 1000، پیش‌فرض 100 |
| `offset` | body | integer | اختیاری | ≥ 0، پیش‌فرض 0 |

### 2.15 Distance — `GET /api/v1/spatial/distance`

| پارامتر | In | نوع | اجباری | محدودیت / توضیح |
|---------|----|-----|--------|-----------------|
| `from_lat` | query | float | **اجباری** | -90 تا 90 |
| `from_lng` | query | float | **اجباری** | -180 تا 180 |
| `to_lat` | query | float | **اجباری** | -90 تا 90 |
| `to_lng` | query | float | **اجباری** | -180 تا 180 |

### 2.16 Buffer — `POST /api/v1/spatial/buffer`

| پارامتر | In | نوع | اجباری | محدودیت / توضیح |
|---------|----|-----|--------|-----------------|
| `geometry` | body | GeoJSON Geometry | **اجباری** | هر Geometry معتبر |
| `distance` | body | float | **اجباری** | متر؛ >0 و ≤ 100000 |
| `segments` | body | integer | اختیاری | تعداد قطعات تقریب دایره، 4 تا 64، پیش‌فرض 8 |

---

## 3. جدول Output

> همه پاسخ‌ها در قالب پاسخ استاندارد بخش 0 هستند؛ جدول‌های زیر ساختار فیلد `data` را نشان می‌دهند.

### 3.1 Health Check — `200 OK` (در صورت سلامت کامل)

| فیلد | نوع | توضیح |
|------|-----|-------|
| `data.status` | string | `"ok"`؛ فقط در صورت در دسترس بودن سرویس و دیتابیس |
| `data.database` | string | در پاسخ 200 مقدار `"connected"` است |
| `data.version` | string | نسخه API |
| `data.timestamp` | string (ISO 8601) | زمان سرور |

**رفتار Health Check:** اگر سرویس و دیتابیس هر دو در دسترس باشند، پاسخ `200` با `success=true` و `data.status="ok"` برمی‌گردد. اگر دیتابیس در دسترس نباشد، پاسخ `503` با ساختار استاندارد Error (`success=false`, `error.code="SERVICE_UNAVAILABLE"`) برگردانده می‌شود؛ در این حالت پاسخ Success با `database="disconnected"` ارسال نمی‌شود.

### 3.2 List Layers — `200 OK`

| فیلد | نوع | توضیح |
|------|-----|-------|
| `data[]` | array<Layer> | لیست لایه‌ها |
| `data[].id` | string | شناسه لایه |
| `data[].name` | string | نام |
| `data[].description` | string / null | توضیح |
| `data[].geometry_type` | string | نوع Geometry |
| `data[].srid` | integer | همیشه 4326 |
| `data[].feature_count` | integer | تعداد Feature ها |
| `data[].created_at` | string (ISO 8601) | زمان ایجاد |
| `meta.count / total / limit / offset` | integer | اطلاعات صفحه‌بندی |

### 3.3 Get Layer — `200 OK`

| فیلد | نوع | توضیح |
|------|-----|-------|
| `data` | Layer | همان فیلدهای Layer در 3.2 |
| `data.bbox` | array<float>[4] / null | محدوده لایه `[minLng,minLat,maxLng,maxLat]` |

### 3.4 Create Layer — `201 Created`

| فیلد | نوع | توضیح |
|------|-----|-------|
| `data` | Layer | لایه ساخته‌شده (با `feature_count = 0`) |

### 3.5 Delete Layer — `200 OK`

| فیلد | نوع | توضیح |
|------|-----|-------|
| `data.id` | string | شناسه لایه حذف‌شده |
| `data.deleted` | boolean | `true` |
| `data.deleted_features` | integer | تعداد Feature های حذف‌شده |

### 3.6 List Features — `200 OK`

| فیلد | نوع | توضیح |
|------|-----|-------|
| `data.type` | string | `"FeatureCollection"` |
| `data.features[]` | array<Feature> | لیست Feature ها (ساختار بخش 0.3) |
| `meta.count / total / limit / offset` | integer | اطلاعات صفحه‌بندی |

### 3.7 Get Feature — `200 OK`

| فیلد | نوع | توضیح |
|------|-----|-------|
| `data` | Feature | یک GeoJSON Feature شامل `id`, `geometry`, `properties` |

### 3.8 Create Feature — `201 Created`

| فیلد | نوع | توضیح |
|------|-----|-------|
| `data` | Feature | Feature ساخته‌شده با `id` تولیدشده توسط سرور |

### 3.9 Update Feature — `200 OK`

| فیلد | نوع | توضیح |
|------|-----|-------|
| `data` | Feature | Feature به‌روزشده (با `updated_at` جدید) |

### 3.10 Delete Feature — `200 OK`

| فیلد | نوع | توضیح |
|------|-----|-------|
| `data.id` | string | شناسه Feature حذف‌شده |
| `data.deleted` | boolean | `true` |

### 3.11 Nearby Search — `200 OK`

| فیلد | نوع | توضیح |
|------|-----|-------|
| `data.type` | string | `"FeatureCollection"` |
| `data.features[]` | array<Feature> | مرتب‌شده بر اساس فاصله (صعودی) |
| `data.features[].properties.distance_m` | float | فاصله تا نقطه مرجع (متر) |
| `meta.count / total / limit / offset` | integer | اطلاعات صفحه‌بندی و تعداد نتایج |

### 3.12 Nearest Feature — `200 OK`

| فیلد | نوع | توضیح |
|------|-----|-------|
| `data.type` | string | `"FeatureCollection"` |
| `data.features[]` | array<Feature> | حداکثر `k` Feature، مرتب‌شده بر اساس فاصله |
| `data.features[].properties.distance_m` | float | فاصله (متر) |

### 3.13 Within Polygon — `200 OK`

| فیلد | نوع | توضیح |
|------|-----|-------|
| `data.type` | string | `"FeatureCollection"` |
| `data.features[]` | array<Feature> | Feature های کاملاً داخل Polygon |
| `meta.count / total / limit / offset` | integer | اطلاعات صفحه‌بندی و تعداد نتایج |

### 3.14 Intersects — `200 OK`

| فیلد | نوع | توضیح |
|------|-----|-------|
| `data.type` | string | `"FeatureCollection"` |
| `data.features[]` | array<Feature> | Feature های دارای تقاطع |
| `meta.count / total / limit / offset` | integer | اطلاعات صفحه‌بندی و تعداد نتایج |

### 3.15 Distance — `200 OK`

| فیلد | نوع | توضیح |
|------|-----|-------|
| `data.distance_m` | float | فاصله (متر) |
| `data.distance_km` | float | فاصله (کیلومتر) |
| `data.method` | string | `"haversine"` یا `"geography"` |

### 3.16 Buffer — `200 OK`

| فیلد | نوع | توضیح |
|------|-----|-------|
| `data.type` | string | `"Feature"` |
| `data.geometry` | GeoJSON Polygon / MultiPolygon | Buffer ساخته‌شده |
| `data.properties.distance_m` | float | فاصله Buffer |
| `data.properties.area_m2` | float | مساحت تقریبی |

---

## 4. جدول Error Cases

### 4.1 کدهای وضعیت HTTP مورد استفاده

| Status | معنی | کد خطا (`error.code`) |
|--------|------|----------------------|
| 200 | موفق | — |
| 201 | ایجاد موفق | — |
| 400 | درخواست نامعتبر (فرمت اشتباه) | `BAD_REQUEST` / `INVALID_GEOMETRY` / `INVALID_BBOX` |
| 404 | منبع یافت نشد | `NOT_FOUND` |
| 405 | متد مجاز نیست | `METHOD_NOT_ALLOWED` |
| 409 | تداخل (مثلاً نام تکراری) | `CONFLICT` |
| 413 | حجم درخواست زیاد است | `PAYLOAD_TOO_LARGE` |
| 415 | Content-Type پشتیبانی نمی‌شود | `UNSUPPORTED_MEDIA_TYPE` |
| 422 | خطای اعتبارسنجی (فرمت درست، مقدار نامعتبر) | `VALIDATION_ERROR` |
| 500 | خطای داخلی سرور | `INTERNAL_ERROR` |
| 503 | سرویس / دیتابیس در دسترس نیست | `SERVICE_UNAVAILABLE` |

### 4.2 خطاهای هر Endpoint

| Endpoint | شرط خطا | Status | `error.code` |
|----------|---------|--------|--------------|
| GET /health | دیتابیس در دسترس نیست | 503 | `SERVICE_UNAVAILABLE` |
| GET /layers | `limit` یا `offset` خارج از بازه / غیرعددی | 422 | `VALIDATION_ERROR` |
| GET /layers | `geometry_type` نامعتبر | 422 | `VALIDATION_ERROR` |
| GET /layers/{layer_id} | لایه وجود ندارد | 404 | `NOT_FOUND` |
| POST /layers | JSON نامعتبر | 400 | `BAD_REQUEST` |
| POST /layers | فیلد اجباری (`name`, `geometry_type`) ناقص | 422 | `VALIDATION_ERROR` |
| POST /layers | نام تکراری | 409 | `CONFLICT` |
| POST /layers | Content-Type غیر JSON | 415 | `UNSUPPORTED_MEDIA_TYPE` |
| DELETE /layers/{layer_id} | لایه وجود ندارد | 404 | `NOT_FOUND` |
| GET /layers/{layer_id}/features | لایه وجود ندارد | 404 | `NOT_FOUND` |
| GET /layers/{layer_id}/features | Invalid bbox format or coordinate values | 400 | `INVALID_BBOX` |
| GET /layers/{layer_id}/features | Invalid date value | 422 | `VALIDATION_ERROR` |
| GET /layers/{layer_id}/features | Database unavailable | 503 | `DATABASE_UNAVAILABLE` |
| GET /layers/{layer_id}/features | `limit`/`offset` نامعتبر | 422 | `VALIDATION_ERROR` |
| GET /layers/{layer_id}/features/{feature_id} | لایه وجود ندارد، Feature وجود ندارد یا متعلق به Layer نیست | 404 | `NOT_FOUND` |
| POST /layers/{layer_id}/features | لایه وجود ندارد | 404 | `NOT_FOUND` |
| POST /layers/{layer_id}/features | GeoJSON ساختاریافته نادرست یا Geometry نامعتبر | 400 | `INVALID_GEOMETRY` |
| POST /layers/{layer_id}/features | مختصات خارج از بازه یا نوع Geometry ناسازگار با لایه | 422 | `VALIDATION_ERROR` |
| POST /layers/{layer_id}/features | حجم `properties` بیش از حد | 413 | `PAYLOAD_TOO_LARGE` |
| PUT /layers/{layer_id}/features/{feature_id} | لایه یا Feature وجود ندارد | 404 | `NOT_FOUND` |
| PUT /layers/{layer_id}/features/{feature_id} | هیچ‌کدام از `geometry`/`properties` ارسال نشده | 422 | `VALIDATION_ERROR` |
| PUT /layers/{layer_id}/features/{feature_id} | Geometry نامعتبر | 400 | `INVALID_GEOMETRY` |
| PUT /layers/{layer_id}/features/{feature_id} | Feature در Layer مشخص‌شده وجود ندارد یا متعلق به آن نیست | 404 | `NOT_FOUND` |
| PUT /layers/{layer_id}/features/{feature_id} | Body خالی یا JSON غیر Object | 400 | `BAD_REQUEST` |
| DELETE /layers/{layer_id}/features/{feature_id} | لایه وجود ندارد، Feature وجود ندارد یا متعلق به Layer نیست | 404 | `NOT_FOUND` |
| GET /spatial/nearby | `lat`/`lng`/`radius` ناقص | 422 | `VALIDATION_ERROR` |
| GET /spatial/nearby | مقدار خارج از بازه یا غیرعددی | 422 | `VALIDATION_ERROR` |
| GET /spatial/nearby | `layer_id` وجود ندارد | 404 | `NOT_FOUND` |
| GET /spatial/nearest | `lat`/`lng` ناقص یا نامعتبر | 422 | `VALIDATION_ERROR` |
| GET /spatial/nearest | `k` خارج از بازه | 422 | `VALIDATION_ERROR` |
| GET /spatial/nearest | `layer_id` وجود ندارد | 404 | `NOT_FOUND` |
| POST /spatial/within | Geometry نامعتبر یا Polygon باز | 400 | `INVALID_GEOMETRY` |
| POST /spatial/within | نوع Geometry غیر Polygon/MultiPolygon | 422 | `VALIDATION_ERROR` |
| POST /spatial/within | تعداد رأس‌ها بیش از حد | 413 | `PAYLOAD_TOO_LARGE` |
| POST /spatial/within | `layer_id` وجود ندارد | 404 | `NOT_FOUND` |
| POST /spatial/intersects | Geometry نامعتبر | 400 | `INVALID_GEOMETRY` |
| POST /spatial/intersects | `layer_id` وجود ندارد | 404 | `NOT_FOUND` |
| GET /spatial/distance | یکی از مختصات ناقص یا خارج از بازه | 422 | `VALIDATION_ERROR` |
| POST /spatial/buffer | Geometry نامعتبر | 400 | `INVALID_GEOMETRY` |
| POST /spatial/buffer | `distance` ≤ 0 یا بیش از سقف | 422 | `VALIDATION_ERROR` |
| همه Endpoint ها | مسیر ناموجود | 404 | `NOT_FOUND` |
| همه Endpoint ها | متد HTTP پشتیبانی‌نشده | 405 | `METHOD_NOT_ALLOWED` |
| همه Endpoint ها | بدنه JSON از نظر نحوی نامعتبر است | 400 | `BAD_REQUEST` |
| همه Endpoint ها | خطای پیش‌بینی‌نشده سرور یا خطای Query دیتابیس | 500 | `INTERNAL_ERROR` |

### 4.3 نمونه پاسخ خطا

```json
{
  "success": false,
  "error": {
    "code": "INVALID_BBOX",
    "message": "فرمت bbox باید minLng,minLat,maxLng,maxLat باشد.",
    "details": [{ "field": "bbox", "issue": "expected 4 comma-separated numbers" }]
  }
}
```

---

## 5. نمونه درخواست/پاسخ

**Nearby Search**

```
GET /api/v1/spatial/nearby?lat=35.6892&lng=51.3890&radius=1000&category=hospital&limit=2
```

```json
{
  "success": true,
  "data": {
    "type": "FeatureCollection",
    "features": [
      {
        "type": "Feature",
        "id": "f_1001",
        "geometry": { "type": "Point", "coordinates": [51.3901, 35.6899] },
        "properties": {
          "layer_id": "l_01",
          "name": "بیمارستان نمونه",
          "category": "hospital",
          "distance_m": 142.7
        }
      }
    ]
  },
  "meta": { "count": 1 }
}
```

**Create Feature**

```
POST /api/v1/layers/l_01/features
Content-Type: application/json
```

```json
{
  "type": "Feature",
  "geometry": { "type": "Point", "coordinates": [51.3890, 35.6892] },
  "properties": { "name": "نقطه جدید", "category": "park" }
}
```

---

## 6. تصمیم‌های رفتاری تکمیلی

- **Pagination:** در Endpointهای لیستی و جستجوی مکانی که `limit` دارند، `offset` نیز پشتیبانی می‌شود؛ `meta.count` تعداد آیتم‌های همین صفحه و `meta.total` تعداد کل نتایج منطبق پیش از صفحه‌بندی است.
- **Update Feature:** رفتار PUT مطابق توضیح بخش 2.9 است؛ فیلد ارسال‌نشده حفظ می‌شود و `properties` ارسالی جایگزین کامل قبلی خواهد شد.
- **Delete Layer:** حذف Layer به‌صورت Cascade و همراه با Featureهای وابسته انجام می‌شود.
- **Feature ownership:** در مسیرهای شامل `layer_id` و `feature_id`، Feature باید متعلق به همان Layer باشد؛ در غیر این صورت `404 NOT_FOUND` برمی‌گردد.
- **JSON parsing:** JSON نامعتبر یا Body با نوع سطح بالا غیر Object برای عملیات نیازمند Body، `400 BAD_REQUEST` برمی‌گرداند.

## 7. نکات و موارد باز برای تأیید تیم

1. نیاز به احراز هویت (401/403) در فازهای بعد بررسی شود.
2. در صورت نیاز به سیستم مختصات دیگر (مثلاً EPSG:3857)، پارامتر `srid` به Endpoint ها اضافه شود.
3. سقف‌های عددی (limit، radius، تعداد رأس) پس از تست عملکرد دیتابیس نهایی شود.
4. در صورت نیاز به Bulk Import (آپلود GeoJSON)، Endpoint جداگانه به این سند اضافه خواهد شد.
