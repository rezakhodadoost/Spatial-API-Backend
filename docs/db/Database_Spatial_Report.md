# گزارش دیتابیس و Queryهای مکانی — Task 3

**مسئول:** مسعود (Database & Spatial Query Development)
**همکاران وابسته:** پرنیان (Router/Schema)، عرفان (منطق مکانی)، مبینا و همتا (داده)، علی (QA)

---

## ۱. خلاصه وضعیت

| مورد | وضعیت |
|---|---|
| تنظیمات اتصال از Environment Variables | انجام شد (`config/settings.py`, `.env.example`) |
| `.env` در `.gitignore` | تأیید شد (الگوی `.env` از قبل وجود دارد) |
| Connection Pool + مدیریت Session | انجام شد (`backend/db/connection.py`) |
| توابع `neighborhoods` / `services` / `landcover` | انجام شد (`backend/repositories/`) |
| Query مکانی نقطه‌در‌چندضلعی برای `/context` | انجام شد و روی PostGIS واقعی تست شد |
| بررسی SRID و تبدیل مختصات | انجام شد (تبدیل خودکار نقطه به SRID لایه) |
| NDVI / LST | **داده واقعی موجود نیست** (بخش ۵) |
| تست روی دیتابیس **واقعی تیم** | **انجام نشده** — دیتابیس/دامپ در Repository نبود (بخش ۳) |

## ۲. نکتهٔ مهم: ساختار جدول‌ها فرض‌شده است

در Repository و zip پروژه هیچ دیتابیس، دامپ یا فایل داده‌ای وجود ندارد. بنابراین نام جدول‌ها و ستون‌ها را از `docs/data/Data_Schema_Report.md` گرفتم:

- `neighborhoods`: `area_id, name, area_code, area_size, area_unit, source_name, geom`
- `services`: `service_id, name, service_type, category, address, area_id, source_name, geom`
- `landcover`: `land_cover_id, class_code, class_name, source_name, source_date, geom`

اگر ساختار واقعی فرق دارد، اول `scripts/inspect_db.py` را روی دیتابیس واقعی اجرا کنید؛ نام جدول‌ها و ستون geometry با `.env` قابل تغییر است (`DB_*_TABLE`, `DB_GEOM_COLUMN`) و نام ستون‌های غیرهندسی در بالای هر فایل `*_repository.py` (متغیر `_FIELDS`) تعریف شده است.

## ۳. چیزی که تست شده و چیزی که نشده

تست‌ها روی یک PostgreSQL 16 + PostGIS 3.4 محلی با **دادهٔ ساختگی** (`sql/sample_data_TEST_ONLY.sql`، همه ردیف‌ها با `source_name = TEST_FIXTURE`) اجرا شدند: **۳۲ تست دیتابیس + ۲۶ تست قبلی API، همه موفق**.

پوشش تست‌ها: اتصال و health، pagination، فیلتر نوع خدمت، SQL injection، نقطه داخل محله، نقطه روی مرز مشترک، گوشه، نقطه بیرون از همه محله‌ها، مختصات حدی (۹۰/۱۸۰)، مختصات نامعتبر، لایه با SRID متفاوت (EPSG:32639)، برگشت اتصال‌ها به Pool، فقط‌خواندنی بودن اتصال، جدول ناموجود، عدم نشت اطلاعات اتصال در پیام خطا، و استفاده از ایندکس GiST (با ۲۰ هزار چندضلعی بررسی شد).

**تست‌نشده:** رفتار روی داده و حجم واقعی پروژه. این بخش بعد از دسترسی به دیتابیس اصلی باید با `inspect_db.py` و چند مختصات واقعی بررسی شود.

## ۴. قواعد مکانی

| موضوع | قاعده |
|---|---|
| عملیات | `ST_Intersects(geom, point)`؛ از ایندکس GiST استفاده می‌کند |
| نقطه روی مرز | **داخل** محسوب می‌شود (با `ST_Contains` مرز بیرون می‌افتاد) |
| نقطه روی مرز چند محله | کوچک‌ترین `area_id` (landcover: کوچک‌ترین `land_cover_id`) تا پاسخ قطعی باشد |
| نقطه بیرون از همه محله‌ها | `neighborhood = null` (خطا نیست؛ تصمیم 404 یا 200 با پرنیان) |
| ترتیب مختصات | ورودی `lat, lon` است؛ داخل SQL به‌صورت `ST_MakePoint(lon, lat)` ساخته می‌شود |
| SRID | ورودی همیشه EPSG:4326؛ اگر لایه SRID دیگری دارد، **نقطه** به SRID لایه تبدیل می‌شود (نه برعکس) تا ایندکس کار کند |
| SRID نامشخص (۰) | خطای کنترل‌شده؛ حدس زده نمی‌شود |
| دامنهٔ مختصات | `lat` در [−۹۰, ۹۰]، `lon` در [−۱۸۰, ۱۸۰]، و NaN/Infinity رد می‌شود (لایهٔ دیتابیس هم دوباره چک می‌کند) |

> این قواعد پیشنهاد من هستند. طبق Task، تصمیم نهایی دربارهٔ رفتار مرز (Intersects یا Contains) با عرفان است و در صورت تغییر فقط یک شرط در دو فایل عوض می‌شود.

**Landcover:** پیاده‌سازی فعلی فقط برای لایهٔ **برداری** (Polygon) است. ESA WorldCover که در `Data_Resources_Report.md` پیشنهاد شده Raster است؛ برای استفاده از آن یا باید Polygonize شود و در جدول `landcover` قرار بگیرد، یا Query به `ST_Value` روی Raster تغییر کند.

## ۵. وضعیت NDVI و LST

- در Repository و مستندات، NDVI (Sentinel-2) و LST (Sentinel-3 / CLMS) فقط **پیشنهاد/برنامه** هستند و فایل یا جدولی برایشان وجود ندارد.
- دانلود یا پردازش دادهٔ جدید در این Task الزامی نیست، پس چیزی ساخته نشد.
- رفتار فعلی `/context`: `ndvi = null` و `lst = null` و در `layers` مقدار `no_data_source`.
- اگر روزی آمار منطقه‌ای واقعی تولید شد، کافی است جدول‌های اختیاری `ndvi_zonal_stats` و `lst_zonal_stats` (`sql/schema_zonal_optional.sql`) پر شوند؛ آخرین مشاهدهٔ محلهٔ پیداشده خودکار برگردانده می‌شود. این ساختار **پیشنهاد من** است و باید با نوع واقعی داده (نقطه‌ای یا آمار محدوده‌ای، طبق نظر عرفان) هماهنگ شود.
- مقدار `mean/min/max` فقط وقتی برگردانده می‌شود که در جدول وجود داشته باشد؛ هیچ مقداری ساخته یا تخمین زده نمی‌شود.

## ۶. راهنمای استفاده برای پرنیان (Router)

همه توابع هم‌زمان (sync) هستند و در `backend.repositories` قرار دارند:

| تابع | خروجی |
|---|---|
| `list_neighborhoods(limit, offset, include_geometry=False)` | `(list[dict], total)` |
| `get_neighborhood(area_id)` | `dict` یا `None` |
| `list_services(service_type=None, area_id=None, limit, offset)` | `(list[dict], total)`؛ هر آیتم `longitude/latitude` دارد |
| `list_landcover(class_code=None, limit, offset)` | `(list[dict], total)` بدون geometry |
| `get_context(lat, lon)` | dict با کلیدهای `point, neighborhood, landcover, ndvi, lst, layers` |
| `check_database()` (از `backend.db`) | `{"status": "up" / "down" / "not_configured", "postgis": نسخه یا None}`؛ هرگز Exception نمی‌دهد |

مقدار `layers` برای هر لایه یکی از این‌هاست: `ok`، `no_match` (جدول هست ولی در این نقطه چیزی نیست)، `no_data_source` (جدول/داده وجود ندارد)، `skipped` (محله پیدا نشد و آمار محله‌ای ممکن نیست). با این مقدار می‌شود «نقطه بیرون محدوده» را از «داده وجود ندارد» جدا کرد.

**نگاشت پیشنهادی خطا:**

| Exception | کد HTTP پیشنهادی |
|---|---|
| `DatabaseUnavailableError` | 503 |
| `DatabaseQueryError` | 500 |
| `DatabaseNotConfiguredError` | 503 |
| `ValueError` (مختصات نامعتبر) | 422 |

پیام همهٔ Exceptionها عمداً کلی است (بدون host، user، SQL یا جزئیات driver) و می‌توان مستقیم در پاسخ خطا استفاده کرد.

**نکتهٔ Health:** `health` فعلی هنوز `"database": "not_configured"` ثابت برمی‌گرداند؛ پرنیان با `check_database()["status"]` می‌تواند آن را واقعی کند. Pool به‌صورت تنبل باز می‌شود، پس نیازی به تغییر `main.py` نیست، ولی می‌توان `close_pool()` را در shutdown صدا زد.

## ۷. اتصال و Pool

- Pool هم‌زمان (`psycopg_pool`) با اندازهٔ حداقل/حداکثر از `.env`.
- اتصال‌ها **فقط‌خواندنی** هستند (نوشتن در دیتابیس از این API ممکن نیست) و `statement_timeout` دارند (پیش‌فرض ۱۵ ثانیه).
- هر اتصال بعد از هر درخواست به Pool برمی‌گردد (۲۵ درخواست پشت‌سرهم با Pool سه‌تایی تست شد).
- اگر دیتابیس در زمان راه‌اندازی در دسترس نباشد، برنامه بالا می‌آید و خطاها کنترل‌شده برمی‌گردند.
- همه مقدارها Bound Parameter هستند؛ نام جدول/ستون از تنظیمات اعتبارسنجی‌شده می‌آید و با `sql.Identifier` ساخته می‌شود.

## ۸. محدودیت‌ها و کارهای باقی‌مانده

1. تست روی دیتابیس واقعی تیم (نیاز به دسترسی و `inspect_db.py`).
2. تأیید نام جدول‌ها/ستون‌ها با مبینا و همتا.
3. تصمیم نهایی عرفان دربارهٔ مرز و معنای آماری NDVI/LST.
4. اگر Landcover فقط Raster است، Query آن باید عوض شود.
5. اتصال Routerها به این توابع (کار پرنیان)؛ من فایل‌های Router و Schema را دست نزدم.
6. `README.md` در zip فعلی وسط جدول Features بریده شده بود؛ بخش جدید فقط به انتهای آن اضافه شد.
7. `requirements.txt` اصلی با کدگذاری UTF-16 بود (روی بعضی ابزارها خوانده نمی‌شود)؛ به UTF-8 تبدیل شد و `psycopg`، `psycopg-binary` و `psycopg-pool` به آن اضافه شد.

## ۹. اجرا

```bash
cp .env.example .env              # مقادیر را خودتان پر کنید
python -m scripts.inspect_db      # گزارش read-only ساختار دیتابیس واقعی

# تست روی دیتابیس موقت (نه دیتابیس اصلی):
export TEST_DATABASE_URL=postgresql://user:password@localhost:5432/spatial_test
python -m scripts.init_test_db    # schema + دادهٔ ساختگی (فقط برای تست)
python -m pytest tests -v
```
