# Task 4 — سرویس پوشش زمین، NDVI، LST، GeoJSON، CRS و فیلترها

**مسئول:** مسعود شقاقی  
**هماهنگی لازم:** پرنیان (اتصال به `/context`)، عرفان (منطق NDVI/LST و CRS)، همتا و فرهاد (داده)، علی (QA)

نمونه درخواست/پاسخ‌های واقعی: `docs/spatial/Task4_Examples.md`

---

## ۱. خلاصه وضعیت

| قابلیت | وضعیت |
|---|---|
| `GET /api/v1/landcover` (نقطه و محدوده) | کد کامل؛ روی PostGIS با رستر **ساختگی** تست شد |
| `GET /api/v1/landcover/classes` (جدول کلاس‌ها) | کامل |
| `GET /api/v1/ndvi` و `/api/v1/lst` (نقطه + آمار محدوده) | کد کامل؛ روی رستر ساختگی تست شد |
| GeoJSON `FeatureCollection` استاندارد + اعتبارسنج | کامل (`backend/geojson.py`) |
| فیلتر `bbox`، `class`، `date` (+ `date_from/date_to`) | کامل و ترکیب‌پذیر |
| `limit` / `offset` + `total` | کامل |
| مستند CRS | همین سند، بخش ۶ |
| محاسبهٔ NDVI از باندها | دستور SQL آماده (`sql/ndvi_from_bands.sql`)، با داده ساختگی صحت ریاضی‌اش بررسی شد |
| **داده واقعی** پوشش زمین / NDVI / LST | **در Repository وجود ندارد** (بخش ۲) |
| اتصال به `/context` | تابع آماده است؛ وصل‌کردن در Router با پرنیان (بخش ۹) |

## ۲. داده‌های مورد نیاز (وابستگی‌ها) — مهم

در Repository و zip هیچ رستری وجود ندارد. تمام تست‌ها با رستر **ساختگی** (`sql/sample_raster_TEST_ONLY.sql`، برچسب `TEST_FIXTURE`) انجام شده و هیچ مقدار ساختگی‌ای در کد API نیست؛ اگر جدول یا داده نباشد، API صریحاً `no_data_source` می‌گوید.

برای تکمیل قابلیت‌ها این موارد لازم است (فرهاد تأمین، همتا آماده‌سازی):

| لایه | جدول | چه چیزی لازم است |
|---|---|---|
| پوشش زمین | `landcover_raster` | رستر کلاس (تایل‌شده در PostGIS)، **NoData تعریف‌شده**، یک CRS در کل جدول، `source_name`، `source_date` |
| کلاس‌ها | `landcover_classes` | راهنمای کلاس همان محصولی که بارگذاری شده (مقدار پیکسل، کد، نام، توضیح، رنگ). فایل `sql/landcover_classes_esa_worldcover.sql` فقط راهنمای ESA WorldCover است و فقط در صورتی باید لود شود که رستر واقعاً WorldCover باشد |
| NDVI | `ndvi_raster` | رستر NDVI (یا NDVI مقیاس‌شده با `scale_factor/add_offset`)، `observation_date`، `source_name` |
| LST | `lst_raster` | رستر دما، `observation_date`، `source_name`، `value_unit` (`K` یا `C`)، `scale_factor/add_offset` |

ساخت جدول‌ها: `sql/schema_raster.sql`. بارگذاری فایل رستر: `raster2pgsql -s <SRID> -I -C -M -t 256x256 file.tif schema.table | psql` (مقدار NoData باید در فایل مبدأ یا با `-N` تعریف شود). بررسی نتیجه: `python -m scripts.inspect_db` (بخش «Raster layers» تعداد تایل، CRS، اندازه پیکسل، NoData و بازهٔ تاریخ را می‌دهد).

> اگر پروژه رستر ESA WorldCover را به‌جای جدول برداری Task 3 (`landcover`) بارگذاری کند، `/context` فعلی (که هنوز از جدول برداری استفاده می‌کند) باید به `get_environment_at_point` منتقل شود (بخش ۹).

## ۳. Endpointها

### `GET /api/v1/landcover`

دو حالت (دقیقاً یکی باید انتخاب شود، وگرنه 422):

| حالت | پارامترها | خروجی |
|---|---|---|
| نقطه | `lat`, `lon` (+ `date*`) | کلاس **پیکسلی** که نقطه در آن است |
| محدوده | `bbox` (+ `class`, `date*`, `limit`, `offset`) | `FeatureCollection` از چندضلعی‌های پوشش زمین |

| پارامتر | نوع | توضیح |
|---|---|---|
| `lat` | عدد، −۹۰..۹۰ | EPSG:4326 |
| `lon` | عدد، −۱۸۰..۱۸۰ | EPSG:4326 |
| `bbox` | `maxLat,maxLon,minLat,minLon` | حداکثر مساحت `0.25` درجه‌مربع (`LANDCOVER_MAX_BBOX_DEG2`) |
| `class` | عدد صحیح ≥ ۰ | کد کلاس؛ باید در جدول کلاس‌ها باشد |
| `date` | `YYYY-MM-DD` | تاریخ دقیق |
| `date_from`, `date_to` | `YYYY-MM-DD` | بازه، شامل دو سر؛ با `date` هم‌زمان مجاز نیست |
| `limit` | ۱..۱۰۰۰ | پیش‌فرض ۱۰۰ |
| `offset` | ≥ ۰ | پیش‌فرض ۰ |

`class`، `limit` و `offset` در حالت نقطه رد می‌شوند (422).

### `GET /api/v1/landcover/classes`
فهرست کلاس‌ها: `class_code`, `pixel_value`, `class_name`, `description`, `color_hex`, `source_name`, `source_date`. اگر جدول نباشد، لیست خالی است.

### `GET /api/v1/ndvi` و `GET /api/v1/lst`
همان `lat/lon` یا `bbox` و `date`, `date_from`, `date_to` (بدون `class/limit/offset`، چون خروجی یک شیء است). `bbox` حداکثر `1.0` درجه‌مربع (`INDEX_MAX_BBOX_DEG2`).

| فیلد پاسخ | معنی |
|---|---|
| `mode` | `point` یا `area` |
| `status` | بخش ۴ |
| `value` | فقط در حالت نقطه: مقدار **پیکسل** (در حالت محدوده همیشه `null`) |
| `statistics` | فقط در حالت محدوده: `mean`, `min`, `max`, `valid_pixel_count` |
| `unit` | NDVI: `dimensionless`، LST: `degC` |
| `original_unit`, `original_value` | واحد و مقدار ذخیره‌شده (LST: `K` یا `C`) |
| `valid_range` | بازهٔ معتبر فیزیکی |
| `observation_date`, `sources` | تاریخ و منبع داده‌ای که استفاده شد |
| `resolution` | اندازه پیکسل و CRS رستر ذخیره‌شده (فقط نقطه) |

مقدار نقطه‌ای و آمار محدوده‌ای عمداً هیچ‌وقت با هم در یک فیلد نمی‌آیند (طبق بند ۹ وظایف عرفان).

## ۴. مقادیر `status`

| status | معنی | HTTP |
|---|---|---|
| `ok` | مقدار موجود است | 200 |
| `nodata` | پیکسل/پیکسل‌ها NoData هستند (مثلاً ابر) | 200 |
| `invalid_value` | مقدار خارج از بازهٔ فیزیکی معتبر، رد شد | 200 |
| `unknown_class` | مقدار پیکسل در جدول کلاس‌ها نیست؛ مقدار پیکسل برگردانده می‌شود، نام کلاس `null` | 200 |
| `no_features` | رستر هست ولی هیچ چندضلعی‌ای با فیلترها پیدا نشد | 200 |
| `out_of_coverage` | نقطه/محدوده بیرون از پوشش رستر | 200 |
| `no_data_for_date` | رستر هست ولی با فیلتر تاریخ همخوان نیست | 200 |
| `no_data_source` | جدول رستر وجود ندارد یا خالی است | 200 |
| `error` | فقط در بلوک `get_environment_at_point`: خطای دیتابیس در همان بخش | — |

خطاها با قالب استاندارد پروژه (`{"success": false, "error": {code, message, details}}`):

| کد | HTTP | وقتی |
|---|---|---|
| `VALIDATION_ERROR` | 422 | `lat/lon/limit/offset/class/date` نامعتبر یا ترکیب نادرست پارامترها |
| `INVALID_BBOX` | 400 | قالب، بازه یا ترتیب min/max اشتباه |
| `BBOX_TOO_LARGE` | 400 | مساحت بیش از سقف |
| `DATABASE_UNAVAILABLE` | 503 | اتصال ممکن نیست (بدون افشای host/user) |
| `DATA_INCONSISTENT` | 500 | مثلاً مقیاس/واحد متفاوت داخل یک مشاهده |
| `DATABASE_ERROR` | 500 | سایر خطاهای دیتابیس |

## ۵. کلاس‌های پوشش زمین

ساختار هر کلاس در جدول `landcover_classes`: کد، مقدار پیکسلی متناظر، نام، توضیح، رنگ، منبع و تاریخ. کلاس‌ها **هیچ‌جا در کد ثابت نیستند**. اگر محصول WorldCover باشد، کلاس‌ها (کد = مقدار پیکسل) چنین‌اند:

| کد | نام | رنگ |
|---|---|---|
| 10 | Tree cover | `#006400` |
| 20 | Shrubland | `#FFBB22` |
| 30 | Grassland | `#FFFF4C` |
| 40 | Cropland | `#F096FF` |
| 50 | Built-up | `#FA0000` |
| 60 | Bare / sparse vegetation | `#B4B4B4` |
| 70 | Snow and ice | `#F0F0F0` |
| 80 | Permanent water bodies | `#0064C8` |
| 90 | Herbaceous wetland | `#0096A0` |
| 95 | Mangroves | `#00CF75` |
| 100 | Moss and lichen | `#FAE6A0` |

توضیح‌ها و رنگ‌ها را با راهنمای رسمی نسخهٔ واقعاً استفاده‌شده تطبیق دهید؛ من آن‌ها را از خاطر وارد کرده‌ام و منبع آنلاین را بررسی نکرده‌ام.

## ۶. CRS و مختصات

| مورد | مقدار |
|---|---|
| CRS داده در دیتابیس | هر رستر با CRS خودش (مثلاً UTM 39N برای تهران)؛ **یک CRS برای هر جدول** (اسکریپت `inspect_db` اگر مخلوط باشد هشدار می‌دهد) |
| CRS ورودی API | EPSG:4326 (WGS84)، `lat`/`lon` و `bbox` به درجه |
| CRS خروجی GeoJSON | EPSG:4326 (WGS84)، همان پیش‌فرض RFC 7946 (بدون عضو `crs`) |
| تبدیل | نقطه یا bbox ورودی به CRS رستر تبدیل می‌شود (نه برعکس، تا ایندکس کار کند)؛ چندضلعی‌های خروجی با `ST_Transform` به 4326 برمی‌گردند. تست با رستر EPSG:32639 انجام شده |
| ترتیب مختصات GeoJSON | **`[longitude, latitude]`** |
| SRID صفر/نامشخص | خطای کنترل‌شده؛ حدس زده نمی‌شود |
| اندازه پیکسل در پاسخ | به واحد CRS رستر (درجه برای 4326، متر برای UTM)، همراه فیلد `crs` |

**دو ناهماهنگی در متن Task که باید تیم تأیید کند:**

1. بند ۵ می‌گوید ترتیب GeoJSON `[latitude, longitude]` باشد، ولی بخش «نکات مشترک» همان سند می‌گوید طول سپس عرض. استاندارد GeoJSON (RFC 7946) و QGIS فقط `[lon, lat]` را می‌پذیرند؛ همین پیاده‌سازی شد. `validate_feature_collection` اگر ترتیب برعکس باشد خطای «longitude out of range» می‌دهد.
2. ترتیب `bbox` در Task `maxLat,maxLon,minLat,minLon` است، ولی `/api/v1/layers/{id}/features` موجود از `minLng,minLat,maxLng,maxLat` استفاده می‌کند. طبق Task پیاده‌سازی شد و پاسخ، bbox را با نام‌های صریح (`max_lat`, …) برمی‌گرداند. ترتیب فقط در تابع `parse_bbox` (`backend/services/filters.py`) تعریف شده و تغییرش یک‌خطی است. پیشنهاد: یک ترتیب برای کل پروژه.

## ۷. فیلترها و صفحه‌بندی

**ترتیب اعمال:** bbox (مکانی) ← date (انتخاب تایل) ← class (مقدار پیکسل) ← صفحه‌بندی.

- `bbox`: رستر به bbox بریده و چندضلعی می‌شود؛ هندسهٔ خروجی از bbox بیرون نمی‌زند.
- `class`: فقط چندضلعی‌های آن کلاس.
- `date`/`date_from`/`date_to`: روی `source_date` (پوشش زمین) یا `observation_date` (NDVI/LST)، دو سر شامل. در حالت نقطه و محدوده برای NDVI/LST، **جدیدترین مشاهدهٔ داخل فیلتر** استفاده می‌شود؛ بدون فیلتر، جدیدترین مشاهدهٔ موجود. پوشش زمین با `source_date = NULL` با فیلتر تاریخ بیرون می‌افتد.
- صفحه‌بندی: ترتیب کامل و ثابت `(مقدار پیکسل, شناسه تایل, لبهٔ بالا, لبهٔ چپ, hash هندسه)`؛ تکرار یا جاافتادگی بین صفحه‌ها رخ نمی‌دهد. `meta.total` حتی وقتی `offset` از انتها گذشته باشد درست برمی‌گردد.
- هر کدام از ترکیب‌ها (bbox+class+date+limit+offset) با تست پوشش داده شده‌اند.

**شناسهٔ Feature:** `lc-<مقدار پیکسل>-<۱۰ نویسه از md5 هندسه>`؛ برای داده و bbox یکسان ثابت است. چون چندضلعی‌ها به bbox بریده می‌شوند، با bbox متفاوت شناسهٔ یک ناحیهٔ مرزی می‌تواند فرق کند (برای شناسهٔ مستقل از bbox، چندضلعی‌سازی باید یک‌بار هنگام ورود داده و ذخیره در جدول برداری انجام شود).

**NoData:** در نقطه `status=nodata`؛ در محدوده هیچ چندضلعی‌ای برایش ساخته نمی‌شود (در تست، اثر «بریدگی» روی چندضلعی دیده می‌شود).

## ۸. روش NDVI و LST

### NDVI
- **فرمول:** `NDVI = (NIR − Red) / (NIR + Red)`؛ برای Sentinel-2 L2A: NIR = B08، Red = B04 (هر دو ۱۰ متر).
- **مقیاس:** بازتاب = `(DN + BOA_ADD_OFFSET) / 10000`. برای محصولات با baseline ≥ 04.00 (از ژانویه ۲۰۲۲) `BOA_ADD_OFFSET = −1000` و **باید قبل از نسبت** اعمال شود؛ نادیده‌گرفتنش NDVI را سوگیر می‌کند. مقدار را از متادیتای محصول تأیید کنید.
- **ابر:** با لایهٔ SCL محصول قبل از ورود یا هنگام ورود به NoData تبدیل شود.
- **بازهٔ معتبر:** `[−1, 1]`؛ بیرون آن `invalid_value` (نقطه) یا از آمار حذف (محدوده).
- **ساخت جدول:** `sql/ndvi_from_bands.sql` (روی داده ساختگی بررسی شد: NDVI = 0.8 برای Red=0.05 و NIR=0.45، و NoData ورودی به NoData خروجی می‌رسد).
- اگر NDVI آماده (مثلاً از محصول سرویس‌دهنده) داریم، مستقیم در `ndvi_raster` ذخیره می‌شود و `scale_factor/add_offset` مقیاس را می‌دهد.

### LST
- **روش:** محاسبهٔ دما به محصول بستگی دارد؛ **در این سرویس دما محاسبه نمی‌شود**، فقط محصول آماده خوانده و واحدش تبدیل می‌شود. محصول انتخابی باید توسط عرفان/مبینا نهایی شود (مثلاً LST ساتلایت‌هایی مثل Sentinel-3، MODIS یا Landsat؛ مقیاس و واحد هر کدام را از مستند رسمی همان محصول بگیرید و در `scale_factor`, `add_offset`, `value_unit` ثبت کنید).
- **فرمول مقدار فیزیکی:** `value = pixel × scale_factor + add_offset` به واحد `value_unit`.
- **واحد خروجی:** همیشه `degC`؛ اگر `value_unit = K` باشد `°C = K − 273.15`.
- **بازهٔ معتبر:** `[−90, +90] °C`؛ بیرون آن نامعتبر.
- **آمار:** میانگین/کمینه/بیشینه روی پیکسل‌های معتبر و غیر NoData، سپس تبدیل خطی به °C (برای ضریب مثبت میانگین/کمینه/بیشینه با تبدیل خطی جابه‌جا می‌شوند).
- اگر در یک مشاهده مقیاس یا واحد تایل‌ها فرق کند، خطای `DATA_INCONSISTENT` داده می‌شود نه میانگین بی‌معنی.

### مثال عددی (از تست‌ها، داده ساختگی)
پیکسل خام LST = 15100 با مقیاس 0.02 و واحد K → `15100 × 0.02 = 302.0 K` → `302.0 − 273.15 = 28.85 °C`. پیکسل خام 100 → 2 K → −271.15 °C → `invalid_value`.

## ۹. اتصال به `/context` (برای پرنیان)

```python
from backend.services.environment_service import get_environment_at_point

env = get_environment_at_point(lat, lon)      # optional 3rd arg: DateFilter
# env["landcover"], env["ndvi"], env["lst"]  -> same shape as the point endpoints' "data"
```

- هر بخش مستقل است؛ خطای دیتابیس در یک بخش فقط `status="error"` همان بخش را می‌دهد و بقیه برمی‌گردند (پاسخ جزئی).
- هر بلوک شامل `status`, `message`, تاریخ، منبع و واحد است.
- `get_context` فعلی (Task 3) هنوز `neighborhood` را می‌دهد و برای `ndvi/lst` از جداول اختیاری **آمار منطقه‌ای** استفاده می‌کند. پیشنهاد: Router `/context` همان `neighborhood` را از آن بگیرد و سه بلوک بالا را از `get_environment_at_point`. من `context_repository.py` و Router `/context` را عوض نکردم تا با کار پرنیان تداخل نشود.

## ۱۰. فایل‌ها

**جدید**

| فایل | شرح |
|---|---|
| `backend/routers/landcover.py` | Router `/landcover` و `/landcover/classes` |
| `backend/routers/environment.py` | Router `/ndvi` و `/lst` |
| `backend/services/landcover_service.py`, `environment_service.py` | منطق، وضعیت‌ها، ساخت GeoJSON، تابع `get_environment_at_point` |
| `backend/services/filters.py` | پارس و اعتبارسنجی bbox، date، مد نقطه/محدوده |
| `backend/repositories/raster_landcover_repository.py`, `raster_index_repository.py` | Queryهای رستری |
| `backend/schemas/environment.py` | مدل‌های پاسخ |
| `backend/geojson.py` | ساخت و اعتبارسنجی GeoJSON |
| `backend/api_errors.py` | خطاهای 4xx مشترک |
| `sql/schema_raster.sql`, `landcover_classes_esa_worldcover.sql`, `ndvi_from_bands.sql`, `sample_raster_TEST_ONLY.sql` | ساختار، راهنمای کلاس، دستور NDVI، داده ساختگی تست |
| `tests/test_task4_environment.py` | ۸۱ تست |
| `docs/spatial/*` | این سند و نمونه‌ها |

**تغییر‌یافته (افزودنی، بدون بازنویسی قابلیت‌های قبلی)**

| فایل | تغییر |
|---|---|
| `backend/main.py` | ثبت دو Router جدید |
| `backend/exception_handlers.py` | handler برای `ApiError` و خطاهای دیتابیس (قالب خطای قبلی دست‌نخورده) |
| `config/settings.py`, `.env.example` | تنظیمات جداول رستر و سقف bbox |
| `backend/db/exceptions.py`, `backend/db/__init__.py` | `DataIntegrityError` |
| `backend/repositories/_common.py` | کمک‌های رستر/تاریخ/bbox |
| `scripts/inspect_db.py`, `scripts/init_test_db.py` | بخش رستر و گزینه `--with-raster` |
| `README.md` | بخش Task 4 |

## ۱۱. تست و محدودیت‌ها

- **۱۳۹ تست موفق** (۸۱ تست Task 4 + ۳۲ تست دیتابیس Task 3 + ۲۶ تست قبلی API) روی PostgreSQL 16 / PostGIS 3.4 با رستر ساختگی. شامل مسیرهای قبلی `health`، `layers`، `features`، `spatial` و خطای `INVALID_BBOX` قبلی.
- ایندکس GiST روی `ST_ConvexHull(rast)` در Query پلان استفاده می‌شود.
- **مسیرهای Raster Metadata/Download در zip من وجود نداشت** (فقط `health`، `layers`، `features`، `spatial`)؛ بنابراین سازگاری با آن‌ها را نتوانستم تست کنم. مسیرهای جدید با پیشوند `/api/v1/landcover|ndvi|lst` هستند و با مسیرهای قبلی برخورد نام ندارند، ولی علی باید رگرسیون کامل را روی شاخهٔ اصلی اجرا کند.
- تست روی **داده و حجم واقعی** انجام نشده؛ هزینهٔ چندضلعی‌سازی روی رستر ۱۰ متری بزرگ را سقف bbox و `statement_timeout` محدود می‌کند.
- ST_Clip/MapAlgebra فرض می‌کند باند NoData دارد؛ `inspect_db` تایل‌های بدون NoData را گزارش می‌دهد.
- یادداشت فنی: `ST_MapAlgebra` مقدار NoData باند خروجی را از ورودی نگه می‌دارد؛ در کد صراحتاً با `ST_SetBandNoDataValue` اصلاح شد (در تست LST این اشتباه آمار را خراب می‌کرد).
- مقادیر LST بدون محصول و مستند رسمی انتخاب‌شده، فقط تبدیل واحد می‌شوند.

## ۱۲. موارد باقی‌مانده

1. تأمین و ورود رستر واقعی پوشش زمین، NDVI و LST (فرهاد/همتا) و اجرای `inspect_db`.
2. تأیید ترتیب `bbox` و ترتیب مختصات GeoJSON توسط تیم.
3. نهایی‌کردن محصول LST و مقیاس/واحد آن (عرفان/مبینا).
4. وصل‌کردن `/context` به `get_environment_at_point` (پرنیان).
5. تأیید راهنمای کلاس‌ها با مستند رسمی نسخهٔ استفاده‌شده.
6. رگرسیون کامل روی شاخهٔ اصلی (علی)، شامل Raster Metadata/Download.
