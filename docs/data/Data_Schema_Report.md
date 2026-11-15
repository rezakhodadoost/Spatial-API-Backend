# Data Schema & Metadata Report
## گزارش بررسی و پیشنهاد ساختار داده‌ها و Metadata پروژه Spatial API

---

## 1. اطلاعات تسک

| عنوان | توضیحات |
|---|---|
| نام پروژه | Spatial API Backend |
| نام تسک | Data Schema & Metadata Design |
| مسئول تسک |رضاخدادوست |
| فایل مستند | Data_Schema_Report.md |
| وضعیت | پیشنهاد اولیه ساختار داده |
| مرحله پروژه | قبل از Database Design و Backend Implementation |

---

## 2. هدف تسک

هدف این تسک، بررسی ساختار داده‌های موردنیاز پروژه Spatial API و ارائه یک Schema اولیه برای استفاده در مراحل بعدی طراحی دیتابیس و پیاده‌سازی Backend است.

در این تسک موارد زیر بررسی می‌شوند:

- تعیین فیلدهای موردنیاز Endpointهای پروژه.
- مشخص کردن فیلدهای ضروری و اختیاری.
- تعیین نام، نوع داده و کاربرد هر فیلد.
- بررسی ساختار منابع داده شناسایی‌شده در Data Resources Investigation.
- تعیین سیستم مختصات داده‌های مکانی (CRS).
- بررسی سازگاری CRS منابع مختلف.
- تعریف Metadata اولیه برای لایه‌های مکانی.
- شناسایی فیلدهای ناقص، نامشخص یا ناسازگار.
- پیشنهاد ساختار داده برای استفاده در مراحل بعدی Backend.

---

## 3. محدوده تسک

### موارد داخل محدوده

- بررسی ساختار داده‌ها.
- تعریف Data Fields.
- پیشنهاد Schema اولیه.
- بررسی CRS.
- پیشنهاد Metadata.
- مستندسازی نیازهای داده‌ای Endpointها.
- هماهنگی با مسئول Data Resources.
- هماهنگی با مسئول API Contract.

### موارد خارج از محدوده

- طراحی نهایی جداول دیتابیس.
- پیاده‌سازی PostgreSQL یا PostGIS.
- دانلود و پردازش عملی داده‌ها.
- اجرای ETL و Data Transformation.
- پیاده‌سازی Endpointها.
- نوشتن منطق Spatial Query.
- تعیین نهایی تمامی روابط دیتابیس.

این موارد در مراحل بعدی پروژه انجام خواهند شد.

---

## 4. ارتباط با تسک‌های قبلی

| تسک | ارتباط |
|---|---|
| Investigation | نیازهای کاربردی و سناریوهای استفاده API را مشخص می‌کند. |
| API Contract | Endpointها، ورودی‌ها و خروجی‌های API را تعریف می‌کند. |
| Data Resources Investigation | منابع داده موردنیاز پروژه را شناسایی می‌کند. |
| Data Schema & Metadata | ساختار داده، فیلدها، CRS و Metadata را مشخص می‌کند. |
| Database Design | Schema پیشنهادی را به ساختار واقعی دیتابیس تبدیل می‌کند. |
| Backend Implementation | Endpointها و Spatial Queryها را پیاده‌سازی می‌کند. |

---

# 5. Data Schema پیشنهادی

## 5.1. ساختار اطلاعات محله‌ها (Areas)

هدف: ذخیره اطلاعات محله‌ها و محدوده‌های جغرافیایی آنها.

### جدول پیشنهادی اولیه: Areas

| Field | Data Type | Required | Description |
|---|---|---|---|
| area_id | String / UUID | Yes | شناسه یکتای محله |
| name | String | Yes | نام محله |
| name_local | String | No | نام محله به زبان محلی |
| area_code | String | No | کد رسمی محله |
| area_type | String | No | نوع محدوده جغرافیایی |
| geometry | Polygon / MultiPolygon | Yes | مرز جغرافیایی محله |
| area_size | Float | No | مساحت محله |
| area_unit | String | No | واحد اندازه‌گیری مساحت |
| source_id | String | No | شناسه محله در منبع اصلی |
| source_name | String | Yes | نام منبع داده |
| source_date | Date | No | تاریخ داده منبع |
| created_at | DateTime | No | زمان ایجاد رکورد |
| updated_at | DateTime | No | زمان آخرین به‌روزرسانی |

### توضیحات

- `area_id` شناسه داخلی پیشنهادی برای استفاده در API است.
- `source_id` برای حفظ ارتباط با شناسه اصلی داده منبع استفاده می‌شود.
- `geometry` محدوده مکانی محله را مشخص می‌کند.
- `area_size` در صورت محاسبه از Geometry می‌تواند به‌صورت مقدار مشتق‌شده ذخیره شود.
- واحد مساحت باید مشخص باشد؛ پیشنهاد اولیه `km²` است.

---

## 5.2. ساختار خدمات شهری (Urban Services)

هدف: سازماندهی اطلاعات خدمات شهری مانند بیمارستان، مدرسه، پارک، داروخانه و ایستگاه حمل‌ونقل.

### جدول پیشنهادی اولیه: Services

| Field | Data Type | Required | Description |
|---|---|---|---|
| service_id | String / UUID | Yes | شناسه یکتای خدمت |
| name | String | Yes | نام خدمت |
| service_type | String | Yes | نوع خدمت |
| category | String | No | دسته‌بندی خدمت |
| description | String | No | توضیحات خدمت |
| latitude | Float | No | عرض جغرافیایی |
| longitude | Float | No | طول جغرافیایی |
| geometry | Point | Yes | موقعیت مکانی خدمت |
| address | String | No | آدرس خدمت |
| area_id | String / UUID | No | شناسه محله مرتبط |
| source_id | String | No | شناسه در منبع اصلی |
| source_name | String | Yes | نام منبع داده |
| source_date | Date | No | تاریخ داده منبع |
| created_at | DateTime | No | زمان ایجاد |
| updated_at | DateTime | No | زمان به‌روزرسانی |

### نمونه دسته‌بندی خدمات

| service_type | Description |
|---|---|
| hospital | بیمارستان |
| school | مدرسه |
| pharmacy | داروخانه |
| park | پارک |
| university | دانشگاه |
| public_transport | خدمات حمل‌ونقل عمومی |

### توضیحات

- `service_id` شناسه داخلی API خواهد بود.
- `service_type` برای فیلتر خدمات استفاده می‌شود.
- `geometry` موقعیت مکانی خدمت را ذخیره می‌کند.
- `area_id` در صورت مشخص بودن محله خدمت قابل استفاده است.
- `latitude` و `longitude` می‌توانند از Geometry استخراج شوند؛ نگهداری هم‌زمان آنها در دیتابیس نیازمند تصمیم نهایی است.

---

## 5.3. ساختار پوشش زمین (Land Cover)

هدف: سازماندهی اطلاعات مربوط به طبقه‌بندی پوشش زمین.

### جدول پیشنهادی اولیه: Land Cover

| Field | Data Type | Required | Description |
|---|---|---|---|
| land_cover_id | String / UUID | Yes | شناسه لایه یا رکورد |
| class_code | Integer / String | Yes | کد کلاس پوشش زمین |
| class_name | String | Yes | نام کلاس |
| geometry | Polygon / MultiPolygon | No | محدوده کلاس، در صورت برداری بودن داده |
| raster_value | Integer | No | مقدار پیکسل در داده Raster |
| raster_path | String | No | مسیر یا شناسه فایل Raster |
| resolution | Float | No | تفکیک مکانی داده |
| resolution_unit | String | No | واحد تفکیک مکانی |
| source_name | String | Yes | نام منبع داده |
| source_date | Date | No | تاریخ یا دوره داده |
| crs | String | Yes | سیستم مختصات |
| metadata_id | String / UUID | No | شناسه Metadata مرتبط |

### توضیحات

- Land Cover می‌تواند به شکل Raster یا Vector ارائه شود.
- در داده Raster، `raster_value` نشان‌دهنده مقدار پیکسل است.
- در داده Vector، `geometry` محدوده کلاس را مشخص می‌کند.
- ساختار نهایی باید با فرمت واقعی داده انتخاب‌شده هماهنگ شود.

---

## 5.4. ساختار NDVI

هدف: نگهداری اطلاعات شاخص پوشش گیاهی.

### جدول پیشنهادی اولیه: NDVI

| Field | Data Type | Required | Description |
|---|---|---|---|
| ndvi_id | String / UUID | Yes | شناسه داده NDVI |
| ndvi_value | Float | No | مقدار NDVI |
| geometry | Point / Polygon | No | محدوده یا موقعیت داده |
| raster_path | String | No | مسیر Raster |
| resolution | Float | No | تفکیک مکانی |
| resolution_unit | String | No | واحد تفکیک |
| observation_date | Date | Yes | تاریخ مشاهده |
| source_name | String | Yes | نام منبع داده |
| cloud_coverage | Float | No | درصد پوشش ابر |
| crs | String | Yes | سیستم مختصات |
| metadata_id | String / UUID | No | شناسه Metadata |

### توضیحات

- مقدار NDVI معمولاً در بازه `-1` تا `+1` قرار دارد.
- مقدار NDVI می‌تواند از تصاویر ماهواره‌ای محاسبه شود.
- در صورت استفاده از Raster، مقدار NDVI در زمان درخواست می‌تواند از پیکسل مربوطه استخراج شود.
- ذخیره تمام مقادیر NDVI به‌صورت رکوردهای جداگانه نیازمند تصمیم در Database Design است.

---

## 5.5. ساختار LST

هدف: سازماندهی داده‌های دمای سطح زمین.

### جدول پیشنهادی اولیه: LST

| Field | Data Type | Required | Description |
|---|---|---|---|
| lst_id | String / UUID | Yes | شناسه داده LST |
| lst_value | Float | No | مقدار دمای سطح زمین |
| geometry | Point / Polygon | No | موقعیت یا محدوده |
| raster_path | String | No | مسیر Raster |
| resolution | Float | No | تفکیک مکانی |
| resolution_unit | String | No | واحد تفکیک |
| temperature_unit | String | Yes | واحد دما |
| observation_date | DateTime | Yes | تاریخ و زمان مشاهده |
| source_name | String | Yes | نام منبع |
| crs | String | Yes | سیستم مختصات |
| metadata_id | String / UUID | No | شناسه Metadata |

### توضیحات

- LST نشان‌دهنده Land Surface Temperature است.
- LST با دمای هوای محیط یکسان نیست.
- واحد پیشنهادی دما برای API، `°C` است.
- تبدیل واحد در صورت نیاز باید در لایه پردازش یا API انجام شود.

---

# 6. Data Fields موردنیاز Endpointها

در این بخش، فیلدهای پیشنهادی برای خروجی Endpointهای اولیه API مشخص می‌شوند.

## 6.1. Endpoint: GET /health

| Field | Data Type | Required | Description |
|---|---|---|---|
| status | String | Yes | وضعیت سرویس |
| service | String | Yes | نام سرویس |
| version | String | No | نسخه API |
| timestamp | DateTime | No | زمان پاسخ |

نمونه خروجی:

```json
{
  "status": "healthy",
  "service": "Spatial API",
  "version": "1.0.0"
}
```

---

## 6.2. Endpoint: GET /areas

هدف: دریافت فهرست محله‌ها.

| Field | Data Type | Required | Description |
|---|---|---|---|
| area_id | String | Yes | شناسه محله |
| name | String | Yes | نام محله |
| area_code | String | No | کد محله |
| area_size | Float | No | مساحت |
| area_unit | String | No | واحد مساحت |

---

## 6.3. Endpoint: GET /areas/{area_id}

هدف: دریافت اطلاعات یک محله.

| Field | Data Type | Required | Description |
|---|---|---|---|
| area_id | String | Yes | شناسه محله |
| name | String | Yes | نام محله |
| area_code | String | No | کد محله |
| geometry | GeoJSON Geometry | No | مرز محله |
| area_size | Float | No | مساحت محله |
| area_unit | String | No | واحد مساحت |
| source_name | String | No | منبع داده |

---

## 6.4. Endpoint: GET /services

هدف: دریافت فهرست خدمات شهری.

| Field | Data Type | Required | Description |
|---|---|---|---|
| service_id | String | Yes | شناسه خدمت |
| name | String | Yes | نام خدمت |
| service_type | String | Yes | نوع خدمت |
| category | String | No | دسته‌بندی |
| latitude | Float | No | عرض جغرافیایی |
| longitude | Float | No | طول جغرافیایی |
| address | String | No | آدرس |
| area_id | String | No | شناسه محله |

---

## 6.5. Endpoint: GET /services/nearby

هدف: دریافت خدمات نزدیک به یک موقعیت مشخص.

### ورودی‌های پیشنهادی

| Parameter | Data Type | Required | Description |
|---|---|---|---|
| latitude | Float | Yes | عرض جغرافیایی |
| longitude | Float | Yes | طول جغرافیایی |
| radius | Float | Yes | شعاع جستجو |
| radius_unit | String | No | واحد شعاع |
| service_type | String | No | نوع خدمت |
| limit | Integer | No | تعداد نتایج |

### خروجی پیشنهادی

| Field | Data Type | Required | Description |
|---|---|---|---|
| service_id | String | Yes | شناسه خدمت |
| name | String | Yes | نام خدمت |
| service_type | String | Yes | نوع خدمت |
| distance | Float | Yes | فاصله از نقطه ورودی |
| distance_unit | String | Yes | واحد فاصله |
| latitude | Float | No | عرض جغرافیایی |
| longitude | Float | No | طول جغرافیایی |

---

## 6.6. Endpoint: GET /land-cover/at-point

هدف: دریافت اطلاعات پوشش زمین در یک مختصات.

| Field | Data Type | Required | Description |
|---|---|---|---|
| latitude | Float | Yes | عرض جغرافیایی |
| longitude | Float | Yes | طول جغرافیایی |
| class_code | Integer / String | Yes | کد کلاس |
| class_name | String | Yes | نام کلاس |
| source_name | String | Yes | منبع داده |
| observation_date | Date | No | تاریخ داده |
| resolution | Float | No | تفکیک مکانی |
| resolution_unit | String | No | واحد تفکیک |

---

## 6.7. Endpoint: GET /land-cover/intersect

هدف: دریافت اطلاعات پوشش زمین در یک محدوده.

| Field | Data Type | Required | Description |
|---|---|---|---|
| geometry | GeoJSON Geometry | Yes | محدوده ورودی |
| class_code | Integer / String | No | کد کلاس |
| class_name | String | No | نام کلاس |
| area | Float | No | مساحت کلاس |
| area_unit | String | No | واحد مساحت |
| percentage | Float | No | درصد سهم کلاس |

---

## 6.8. Endpoint: GET /ndvi

هدف: دریافت اطلاعات NDVI برای نقطه یا محدوده.

| Field | Data Type | Required | Description |
|---|---|---|---|
| latitude | Float | No | عرض جغرافیایی |
| longitude | Float | No | طول جغرافیایی |
| geometry | GeoJSON Geometry | No | محدوده مکانی |
| ndvi_value | Float | No | مقدار NDVI |
| observation_date | Date | Yes | تاریخ مشاهده |
| resolution | Float | No | تفکیک مکانی |
| source_name | String | Yes | منبع داده |

نکته: در طراحی نهایی API باید مشخص شود درخواست NDVI به‌صورت نقطه‌ای، محدوده‌ای یا Raster ارائه می‌شود.

---

## 6.9. Endpoint: GET /lst

هدف: دریافت اطلاعات دمای سطح زمین.

| Field | Data Type | Required | Description |
|---|---|---|---|
| latitude | Float | No | عرض جغرافیایی |
| longitude | Float | No | طول جغرافیایی |
| geometry | GeoJSON Geometry | No | محدوده مکانی |
| lst_value | Float | No | مقدار LST |
| temperature_unit | String | Yes | واحد دما |
| observation_date | DateTime | Yes | تاریخ مشاهده |
| source_name | String | Yes | منبع داده |
| resolution | Float | No | تفکیک مکانی |

---

# 7. CRS و سیستم مختصات

## 7.1. تعریف CRS

CRS یا Coordinate Reference System، سیستم مرجع برای نمایش موقعیت جغرافیایی داده‌ها است.

هر داده مکانی باید دارای CRS مشخص باشد تا موقعیت، فاصله، مساحت و عملیات مکانی به‌درستی محاسبه شوند.

## 7.2. CRS پیشنهادی پروژه

| کاربرد | CRS پیشنهادی | توضیحات |
|---|---|---|
| ورودی مختصات API | EPSG:4326 | مختصات جغرافیایی |
| خروجی GeoJSON | WGS 84 | مطابق استاندارد GeoJSON |
| ذخیره اولیه Geometry | EPSG:4326 | پیشنهاد اولیه برای داده‌های جغرافیایی |
| محاسبه فاصله و مساحت | CRS مناسب منطقه | استفاده از CRS متریک یا عملیات Geodesic |
| داده Raster | CRS اصلی منبع | حفظ CRS اصلی در مرحله دریافت |

### نکته مهم

در GeoJSON استاندارد، مختصات بر اساس WGS 84 ارائه می‌شوند و ترتیب مختصات به شکل زیر است:

```json
{
  "type": "Point",
  "coordinates": [
    51.3890,
    35.6892
  ]
}
```

ترتیب مختصات:

```text
[longitude, latitude]
```

نه:

```text
[latitude, longitude]
```

در ورودی‌های API که به‌صورت پارامترهای جداگانه تعریف می‌شوند، می‌توان از `latitude` و `longitude` استفاده کرد؛ اما هنگام تبدیل به GeoJSON باید ترتیب استاندارد رعایت شود.

## 7.3. بررسی سازگاری CRS منابع

| منبع داده | CRS احتمالی | اقدام موردنیاز |
|---|---|---|
| OpenStreetMap | EPSG:4326 | بررسی CRS هنگام دریافت |
| Geofabrik | معمولاً EPSG:4326 | کنترل CRS فایل استخراج‌شده |
| ESA WorldCover | EPSG:4326 | بررسی CRS فایل Raster |
| Sentinel-2 | UTM Zone | تبدیل در صورت نیاز |
| Landsat | UTM Zone | تبدیل در صورت نیاز |
| GHSL | وابسته به محصول | بررسی CRS محصول |
| CLMS | وابسته به محصول | بررسی CRS محصول |

### سیاست پیشنهادی CRS

1. CRS اصلی هر منبع حفظ شود.
2. CRS داده‌ها هنگام دریافت ثبت شود.
3. داده‌ها قبل از عملیات مکانی از نظر CRS بررسی شوند.
4. تبدیل CRS فقط در صورت نیاز انجام شود.
5. تبدیل مختصات در Metadata مستند شود.
6. CRS مناسب برای محاسبه مساحت و فاصله بر اساس منطقه جغرافیایی انتخاب شود.

---

# 8. Metadata Schema پیشنهادی

برای هر لایه داده پروژه، Metadata باید اطلاعات اصلی داده را مشخص کند.

## 8.1. Metadata Fields

| Field | Data Type | Required | Description |
|---|---|---|---|
| metadata_id | String / UUID | Yes | شناسه Metadata |
| layer_name | String | Yes | نام لایه |
| layer_type | String | Yes | نوع داده |
| description | String | Yes | توضیحات لایه |
| source_name | String | Yes | نام منبع |
| source_url | String | No | لینک منبع |
| license | String | No | مجوز داده |
| attribution | String | No | اطلاعات انتساب منبع |
| original_crs | String | Yes | CRS اصلی |
| target_crs | String | No | CRS مقصد |
| resolution | Float | No | تفکیک مکانی |
| resolution_unit | String | No | واحد تفکیک |
| measurement_unit | String | No | واحد اندازه‌گیری |
| coverage | String | No | محدوده پوشش |
| observation_date | Date | No | تاریخ مشاهده |
| update_frequency | String | No | دوره به‌روزرسانی |
| data_format | String | Yes | فرمت داده |
| processing_status | String | No | وضعیت پردازش |
| created_at | DateTime | No | زمان ثبت Metadata |
| updated_at | DateTime | No | زمان آخرین تغییر |

---

## 8.2. نمونه Metadata برای لایه محله‌ها

```json
{
  "metadata_id": "areas_metadata_001",
  "layer_name": "areas",
  "layer_type": "Vector",
  "description": "Neighborhood boundaries",
  "source_name": "OpenStreetMap",
  "source_url": "https://www.openstreetmap.org/",
  "license": "ODbL",
  "original_crs": "EPSG:4326",
  "target_crs": "EPSG:4326",
  "data_format": "GeoJSON",
  "measurement_unit": "km2",
  "processing_status": "not_processed"
}
```

---

## 8.3. نمونه Metadata برای Land Cover

```json
{
  "metadata_id": "landcover_metadata_001",
  "layer_name": "land_cover",
  "layer_type": "Raster",
  "description": "Land cover classification",
  "source_name": "ESA WorldCover",
  "source_url": "https://esa-worldcover.org/",
  "license": "CC BY 4.0",
  "original_crs": "EPSG:4326",
  "data_format": "GeoTIFF",
  "resolution": 10,
  "resolution_unit": "meter",
  "processing_status": "not_processed"
}
```

---

# 9. Data Types و استانداردهای پیشنهادی

| نوع داده | کاربرد |
|---|---|
| String | نام، شناسه متنی، توضیحات |
| Integer | شمارش، کد کلاس |
| Float | مختصات، فاصله، مساحت، NDVI، LST |
| Boolean | وضعیت فعال یا غیرفعال |
| Date | تاریخ داده |
| DateTime | زمان مشاهده یا ثبت |
| UUID | شناسه یکتا |
| Point | موقعیت مکانی نقطه |
| Polygon | محدوده مکانی |
| MultiPolygon | محدوده‌های چندبخشی |
| GeoJSON Geometry | نمایش Geometry در API |
| Raster | داده‌های تصویری و پیکسلی |

### نکات استانداردسازی

- نام فیلدها به‌صورت `snake_case` باشد.
- نام فیلدها در API و Schema تا حد امکان یکسان باشند.
- واحد اندازه‌گیری هر مقدار مشخص شود.
- شناسه داخلی از شناسه منبع جدا باشد.
- مقادیر Nullable و Required در طراحی نهایی مشخص شوند.
- تاریخ‌ها با استاندارد ISO 8601 ارائه شوند.
- داده‌های مکانی دارای CRS مشخص باشند.

---

# 10. ارتباط پیشنهادی داده‌ها

ساختار مفهومی اولیه:

```text
Areas
  |
  | area_id
  |
  +------ Services
  |
  +------ Area Spatial Data


Spatial Layers
  |
  +------ Land Cover
  |
  +------ NDVI
  |
  +------ LST


Metadata
  |
  +------ Areas
  |
  +------ Services
  |
  +------ Land Cover
  |
  +------ NDVI
  |
  +------ LST
```

این ساختار صرفاً ارتباط مفهومی داده‌ها را نمایش می‌دهد و طراحی نهایی روابط دیتابیس نیست.

---

# 11. موارد ناقص یا نیازمند بررسی

| مورد | توضیحات | اقدام موردنیاز |
|---|---|---|
| محدوده جغرافیایی پروژه | شهر یا منطقه هدف هنوز باید نهایی شود | تعیین محدوده پروژه |
| مرز محله‌ها | منبع و ساختار نهایی مرزها نیازمند بررسی است | بررسی منابع رسمی و OSM |
| شناسه محله | شناسه رسمی ممکن است وجود نداشته باشد | تعریف شناسه داخلی |
| خدمات شهری | ساختار داده منابع ممکن است متفاوت باشد | استانداردسازی فیلدها |
| CRS منابع | CRS برخی منابع وابسته به محصول است | بررسی فایل‌های واقعی |
| NDVI | زمان و روش محاسبه هنوز نهایی نیست | تعیین محصول و روش |
| LST | منبع و تفکیک مکانی باید نهایی شود | بررسی محصولات موجود |
| Raster Storage | روش ذخیره و دسترسی Raster مشخص نشده است | تصمیم در Database Design |
| Geometry Storage | ساختار ذخیره Geometry هنوز نهایی نیست | بررسی PostGIS |
| Metadata | اطلاعات واقعی منابع هنوز کامل نشده است | تکمیل پس از دریافت داده |
| API Response | برخی فیلدها باید با API Contract هماهنگ شوند | تطبیق با قرارداد API |

---

# 12. هماهنگی با مسئولان سایر تسک‌ها

## 12.1. هماهنگی با Data Resources Investigation

موارد موردنیاز:

- دریافت نام منابع داده.
- دریافت فرمت فایل‌ها.
- بررسی CRS منابع.
- دریافت اطلاعات مجوز.
- بررسی فیلدهای واقعی موجود در داده‌ها.
- مشخص کردن فیلدهای ناقص.
- بررسی تفکیک مکانی و تاریخ داده.

## 12.2. هماهنگی با API Contract

موارد موردنیاز:

- تطبیق نام Endpointها.
- تطبیق فیلدهای ورودی.
- تطبیق فیلدهای خروجی.
- مشخص کردن Required و Optional.
- تعیین ساختار Response.
- بررسی نوع Geometry موردنیاز.
- مشخص کردن فیلدهای مشترک بین Endpointها.

---

# 13. پیشنهاد ساختار فایل‌های مستندات

```text
docs/
│
├── Investigation_Report.md
│
├── Data_Resources_Report.md
│
├── Data_Schema_Report.md
│
├── API_Contract_Review_Formal_Analysis.md
│
└── Validation_Specification.md
```

در مراحل بعدی می‌توان مستندات تکمیلی را اضافه کرد:

```text
docs/
│
├── Database_Design.md
├── Database_ERD.md
├── Data_Dictionary.md
└── CRS_Transformation_Policy.md
```

---

# 14. نتیجه‌گیری

در این تسک، ساختار اولیه داده‌های موردنیاز پروژه Spatial API پیشنهاد می‌شود.

خروجی این بررسی شامل موارد زیر است:

- فهرست فیلدهای موردنیاز Endpointها.
- Data Schema اولیه برای Areas.
- Data Schema اولیه برای Services.
- Data Schema اولیه برای Land Cover.
- Data Schema اولیه برای NDVI.
- Data Schema اولیه برای LST.
- پیشنهاد CRS.
- Metadata Schema اولیه.
- استانداردهای نام‌گذاری و Data Type.
- فهرست موارد ناقص و نیازمند بررسی.
- پیشنهاد ارتباط مفهومی داده‌ها.

این مستند مبنای اولیه برای طراحی دیتابیس و پیاده‌سازی Backend خواهد بود.

**نکته:** ساختارهای ارائه‌شده در این گزارش پیشنهاد اولیه هستند و پس از بررسی داده‌های واقعی، تطبیق با API Contract و تصمیم‌گیری در Database Design نهایی خواهند شد.

---

# 15. وضعیت تکمیل تسک

| فعالیت | وضعیت |
|---|---|
| بررسی نیازهای اطلاعاتی Endpointها | انجام در سطح پیشنهادی |
| تعیین فیلدهای اولیه | انجام |
| تعیین Required و Optional | انجام در سطح پیشنهادی |
| پیشنهاد Data Schema | انجام |
| پیشنهاد CRS | انجام |
| پیشنهاد Metadata Schema | انجام |
| بررسی ساختار واقعی منابع | نیازمند بررسی فایل‌های واقعی |
| تطبیق نهایی با API Contract | نیازمند هماهنگی |
| تعیین CRS واقعی منابع | نیازمند بررسی فایل‌ها |
| طراحی نهایی Database | خارج از محدوده این تسک |

---


