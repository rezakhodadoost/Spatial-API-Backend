# فهرست مشکلات (Issues Log) — تست و اعتبارسنجی

**گزارش‌دهنده:** علی افشار · **مبنا:** commit `a96070c` (`backend/main.py`، Mock) · **تاریخ:** ۱۴۰۵/۰۹/۳۰ (2026-12-20)

هر مشکل با شناسه `ISS-xx` به تست‌های *strict xfail* در `tests/` وصل است. وقتی مشکل رفع شود، تست مربوط XPASS می‌شود و suite قرمز می‌شود؛ آن‌گاه فقط علامت `xfail` را بردارید (ستون «تست بازبینی»).
شدت: **بالا** = رفتار اشتباه یا داده نادرست به client می‌رسد · **متوسط** = قرارداد نقض می‌شود ولی خروجی خطرناک نیست · **پایین** = ظاهری/سازگاری · **اطلاع** = نیازمند تصمیم، نه باگ قطعی.

| شناسه | شدت | عنوان | مسئول رفع | وضعیت |
|---|---|---|---|---|
| ISS-01 | بالا | فیلتر `bbox` اعمال نمی‌شود | مسعود شقاقی | باز |
| ISS-02 | متوسط | JSON خراب ← 422 با `field:"1"` (انتظار: 400 `BAD_REQUEST`) | پرنیان پیمانی | باز |
| ISS-03 | پایین | پاسخ 405 قالب استاندارد خطا ندارد | پرنیان پیمانی | باز |
| ISS-04 | متوسط | Content-Type نامعتبر ← 422 (انتظار: 415) | پرنیان پیمانی | باز |
| ISS-05 | بالا | مختصات/نوع Geometry در بدنه اعتبارسنجی نمی‌شود | مسعود شقاقی | باز |
| ISS-06 | متوسط | `/spatial/within` نوع Point را می‌پذیرد | مسعود شقاقی | باز |
| ISS-07 | متوسط | Polygon باز (بسته‌نشده) پذیرفته می‌شود | مسعود شقاقی | باز |
| ISS-08 | پایین | پارامتر ناشناخته/تکراری بی‌صدا نادیده گرفته می‌شود | مسعود + عرفان (تصمیم) | نیازمند تصمیم |
| ISS-09 | اطلاع | مقادیر `category` در برابر فهرست مجاز بررسی نمی‌شود | عرفان دوستی (تصمیم) | نیازمند تصمیم |
| ISS-10 | بالا | فیلترهای `date`/`start_date`/`end_date` و `class` پیاده‌سازی نشده‌اند | مسعود شقاقی | باز |
| ISS-11 | بالا | `POST /predict` و `GET /models` وجود ندارند | پرنیان پیمانی | باز (منتظر پیاده‌سازی) |
| ISS-12 | بالا | تناقض Contract و Validation Spec (envelope خطا، فهرست endpoint، نام پارامترها) | عرفان دوستی / مبینا بابایی | نیازمند تصمیم |
| ISS-13 | متوسط | محدوده مطالعه تهران بررسی نمی‌شود | عرفان (تأیید D3) → مسعود | نیازمند تصمیم |
| ISS-14 | پایین | پارس سهل‌گیرانه اعداد: `1e1`، `.5`، `10.0` | مسعود شقاقی | باز |
| ISS-15 | پایین | `nearby`/`nearest`: نبود `distance_m`، meta ناقص | مسعود شقاقی | باز (Mock) |
| ISS-16 | پایین | کلید `"meta": null` در پاسخ‌های غیرلیستی | پرنیان پیمانی | باز |
| ISS-17 | اطلاع | `/health` همیشه `connected` است؛ مسیر 503 قابل تست نیست | پرنیان پیمانی | منتظر اتصال DB |
| ISS-18 | اطلاع | bbox تبهگن (`min == max`) پذیرفته می‌شود | عرفان دوستی (تصمیم) | نیازمند تصمیم |
| ISS-19 | متوسط | محدودیت حجم `properties` (413) اعمال نمی‌شود | پرنیان پیمانی | باز |
| ISS-20 | پایین | `X-Request-ID` / `request_id` در پاسخ‌ها نیست | پرنیان پیمانی | وابسته به ISS-12 |

---

## جزئیات

### ISS-01 — فیلتر bbox اعمال نمی‌شود · شدت بالا
- **بازتولید:** `GET /api/v1/layers/l_01/features?bbox=0,0,1,1`
- **انتظار:** `features: []`, `meta.total: 0` (نقطه در تهران است، bbox در خلیج گینه).
- **واقعی:** 200 با `f_1001` و `total: 1`. کد فقط bbox را اعتبارسنجی می‌کند و بعد از آن مقدار را استفاده نمی‌کند (`backend/main.py`، تابع `list_features`).
- **تست بازبینی:** `test_bbox_outside_returns_nothing`، `test_combined_bbox_outside_and_matching_category_is_empty`.
- **توضیح:** در نسخه Mock با یک Feature ثابت، فیلتر واقعی هم باید روی همان داده کار کند تا قبل از اتصال PostGIS قابل اتکا باشد.

### ISS-02 — JSON خراب · شدت متوسط
- **بازتولید:** `POST /api/v1/spatial/within` با body `{bad` و `Content-Type: application/json`؛ همین‌طور `POST /api/v1/layers`.
- **انتظار:** 400 `BAD_REQUEST` (Contract §4.2 و §6؛ Validation Spec S21 هم 400).
- **واقعی:** 422 `VALIDATION_ERROR` با `details[0].field = "1"` (offset خطای parser) و `issue = "JSON decode error"`.
- **تست بازبینی:** `BODY-10`, `BODY-27`, `test_malformed_json_detail_is_not_a_bare_number`.
- **راه‌حل پیشنهادی:** در `RequestValidationError` handler، خطاهای `type == "json_invalid"` را به 400 تبدیل کنید.

### ISS-03 — 405 خارج از قالب استاندارد · پایین
- **بازتولید:** `DELETE /api/v1/health`
- **انتظار:** `{"success": false, "error": {"code": "METHOD_NOT_ALLOWED", ...}}`
- **واقعی:** 405 با `{"detail": "Method Not Allowed"}` (فقط handler مربوط به 404 ثبت شده است). هدر `Allow` درست است.
- **تست بازبینی:** `RES-05`, `test_405_uses_standard_envelope`.

### ISS-04 — Content-Type نادرست · متوسط
- **بازتولید:** `POST /api/v1/spatial/within` با `Content-Type: text/plain`.
- **انتظار:** 415 `UNSUPPORTED_MEDIA_TYPE`. **واقعی:** 422 `VALIDATION_ERROR`.
- **تست بازبینی:** `BODY-11`.

### ISS-05 — مختصات و نوع Geometry بدنه بررسی نمی‌شود · شدت بالا
- `Geometry.coordinates` در مدل از نوع `Any` است.
- **بازتولید ۱:** `POST /api/v1/layers/l_01/features` با `{"type":"Feature","geometry":{"type":"Point","coordinates":[500,95]}}` ← **201**؛ انتظار 422 (Contract §4.2: مختصات خارج از بازه).
- **بازتولید ۲:** همان endpoint با Polygon در لایه‌ی Point ← 201؛ انتظار 422 (Contract §2.8: نوع باید با `geometry_type` لایه سازگار باشد).
- **بازتولید ۳:** `within`/`intersects` با مختصات `[500, 95]` ← 200؛ انتظار 400/422.
- **اهمیت:** خروجی GeoJSON با lon/lat غیرمجاز، RFC 7946 را نقض می‌کند و در QGIS/PostGIS خطا می‌دهد.
- **تست بازبینی:** `BODY-08`, `BODY-14`, `BODY-29`, `BODY-34`.

### ISS-06 — `within` نوع Point را می‌پذیرد · متوسط
- **بازتولید:** `POST /spatial/within` با `{"geometry": {"type":"Point","coordinates":[51.4,35.7]}}`.
- **انتظار:** 422 `VALIDATION_ERROR` (Contract §4.2: فقط Polygon/MultiPolygon). **واقعی:** 200. **تست:** `BODY-06`.

### ISS-07 — Polygon باز پذیرفته می‌شود · متوسط
- **بازتولید:** `POST /spatial/within` با ring چهارنقطه‌ای که نقطه اول و آخر یکی نیستند.
- **انتظار:** 400 `INVALID_GEOMETRY`. **واقعی:** 200. **تست:** `BODY-07`.

### ISS-08 — پارامتر ناشناخته/تکراری · پایین
- **بازتولید:** `GET .../features?limt=5` و `?limit=5&limit=10` ← هر دو 200 و بدون خطا.
- **انتظار (Validation Spec C6/C7، D6 «پیشنهادی»):** 400 `UNKNOWN_PARAMETER` / `DUPLICATE_PARAMETER`.
- **ریسک عملی:** غلط املایی (`limt`) بی‌صدا نادیده گرفته می‌شود و client فکر می‌کند محدودیت اعمال شده است.
- **نیاز به تصمیم:** این سخت‌گیری در Contract نیست؛ عرفان تأیید کند.
- **تست بازبینی:** `PAGE-21`, `PAGE-22`.

### ISS-09 — enum مقادیر category · اطلاع
- `category=xyz` ← 200 با نتیجه خالی؛ مطابق Contract §2.6 (فیلتر آزاد). Validation Spec V10 (موقت) انتظار 422 `INVALID_ENUM_VALUE` دارد.
- تا نهایی‌شدن فهرست category/class (O3) باگ حساب نشد؛ رفتار فعلی با تست عبوری `test_unknown_category_is_empty_not_error` ثبت شده است.

### ISS-10 — فیلترهای date و class پیاده‌سازی نشده · شدت بالا
- **بازتولید:** `GET .../features?date=2025-02-30`، `?date=abc`، `?class=water`، `?start_date=2025-06-01&end_date=2025-01-01`.
- **انتظار:** 422 برای قالب/تاریخ/enum نامعتبر، 400 `INVALID_PARAMETER_COMBINATION` برای ترکیب‌های ممنوع، و حذف رکوردهای نامنطبق.
- **واقعی:** هر ۱۹ ورودی نامعتبر تاریخ/ترکیب تاریخ/class با **200 و داده فیلترنشده** پاسخ داده می‌شود؛ client از خطای خود آگاه نمی‌شود.
- **ملاحظه:** Validation Spec این فیلترها را روی `/landcover` تعریف کرده که وجود ندارد؛ تست‌ها موقتاً روی `/layers/{id}/features` نوشته شده‌اند (ISS-12).
- **تست بازبینی:** `DATE-05..20`, `CLASS-01..03`, `test_date_filter_excludes_non_matching_records`, `test_class_filter_excludes_non_matching_records`.

### ISS-11 — endpoint پیش‌بینی وجود ندارد · شدت بالا
- `POST /api/v1/predict` و `GET /api/v1/models` ← 404 `NOT_FOUND`.
- ۳۳ تست آماده (`tests/test_prediction_endpoint.py`) بر اساس Validation Spec V17–V20 نوشته شده و با ادغام endpoint فعال می‌شود. کدهای خطا عمداً بررسی نمی‌شوند تا ISS-12 حل شود؛ فقط وضعیت HTTP و `success=false`.
- **نیاز از پرنیان/عرفان:** قرارداد دقیق ورودی/خروجی موفق (نام فیلدهای پاسخ) تا تست خروجی موفق دقیق‌تر شود.

### ISS-12 — تناقض Contract و Validation Spec · شدت بالا (مانع هماهنگی)
| موضوع | API Contract | Validation Spec |
|---|---|---|
| فهرست endpoint | ۱۶ endpoint عمومی (`/layers`, `/spatial/*`) | ۹ endpoint تهران (`/neighborhoods`, `/services`, `/landcover`, `/context`, `/predict`, `/models`) |
| قالب خطا | `{success, error:{code,message,details[{field,issue}]}}` | `{error:{...,details[{field,location,code,message,received}]}, status, path, request_id, timestamp}` |
| bbox نامعتبر | 400 `INVALID_BBOX` | 422 `INVALID_BBOX` |
| نام پارامترها | `lng`, `radius` | `lon`, `radius_m` |
| سقف limit | 1000 / 500 / 100 (بسته به endpoint) | 100 |
| JSON خراب / آرایه به‌جای شیء | 400 | 400 / 422 |
- تست‌ها از Contract پیروی می‌کنند چون کد بر مبنای آن است. تا تصمیم نهایی، قالب خطا و نام پارامترها نباید تغییر کند و تست‌های `/predict` وابسته به آن‌اند.

### ISS-13 — محدوده مطالعه · متوسط
- `GET /spatial/nearby?lat=48.85&lng=2.35&radius=500` (پاریس) ← 200. جابه‌جایی lat/lng (`lat=51.4&lng=35.7`) هم 200 و بدون هشدار.
- **انتظار (Validation Spec §5، D3 موقت):** 422 `OUT_OF_STUDY_AREA` و `hint` جابه‌جایی. **نیاز:** تأیید محدوده نهایی تهران توسط Data Curation. **تست:** `COORD-25`, `COORD-26`.

### ISS-14 — پارس سهل‌گیرانه عدد · پایین
- پذیرفته می‌شود: `lat=1e1`, `lat=.5`, `limit=10.0`. Validation Spec §4 این‌ها را رد می‌کند (Contract ساکت است). توجه: `limit=+5` و فاصله ابتدای مقدار (`%2020`) طبق همان سند معتبرند (regex با `[+-]?` و trim قبل از بررسی) و مغایرت حساب نمی‌شوند.
- رفتار سخت‌گیرانه‌تر نیازمند regex روی رشته خام است. **تست:** `COORD-27`, `COORD-28`, `PAGE-20`.

### ISS-15 — nearby / nearest · پایین (Mock)
- Contract §3.11/3.12: `properties.distance_m` و مرتب‌سازی صعودی. واقعی: `distance_m` وجود ندارد.
- `nearest` فقط `meta: {"count": 1}` با `total/limit/offset = null` برمی‌گرداند.
- **تست:** `test_distance_property_present`, `test_nearest_meta_is_complete`. تست ترتیب (`test_nearby_sorted_by_distance`) تا وجود ≥۲ داده skip است.

### ISS-16 — `meta: null` · پایین
- `/health` و `/spatial/distance` کلید `"meta": null` دارند؛ Contract §0.1 meta را فقط برای پاسخ‌های لیستی تعریف کرده. راه‌حل: `response_model_exclude_none=True`. **تست:** `test_meta_absent_on_non_list_responses`.

### ISS-17 — health ثابت · اطلاع
- `database: "connected"` ثابت است؛ سناریوی 503 `SERVICE_UNAVAILABLE` (Contract §3.1) قابل بازتولید نیست. تست `test_health_returns_503_when_database_down` تا اتصال PostGIS skip است.

### ISS-18 — bbox تبهگن · اطلاع
- `bbox=51.5,35.6,51.5,35.8` (minLng = maxLng) ← 200. Contract فقط `min > max` را خطا می‌داند؛ Validation Spec (§5) `min < max` سخت‌گیرانه می‌خواهد. تا تصمیم، تستی ثبت نشده.

### ISS-19 — حجم properties · متوسط
- `properties` بیش از 10 KB (۲۰٬۰۰۰ کاراکتر) ← 201. **انتظار:** 413 `PAYLOAD_TOO_LARGE` (Contract §2.8 و §4.2). همین‌طور سقف ۱۰۰۰ رأس `within` تست نشده چون هیچ‌کدام اعمال نمی‌شود. **تست:** `BODY-32`.

### ISS-20 — شناسه درخواست · پایین
- هیچ پاسخی `X-Request-ID` ندارد؛ Validation Spec §10 آن را الزامی می‌داند. وابسته به تصمیم ISS-12. **تست:** `test_request_id_header_present`.

---

## مواردی که تست نشده‌اند (دلیل)
- **Upload فایل (image/raster):** در کد و Contract وجود ندارد و هنوز تصویب نشده؛ قواعد تست آماده در Validation Spec §۱۱-۲ ثبت است (نوع/magic bytes، 10 MB، نام UUID، پاک‌سازی temp).
- **PostGIS / عملکرد / spatial index:** Backend هنوز به DB وصل نیست.
- **احراز هویت و rate-limit (401/403/429):** در این فاز فعال نیستند.
- **چندصفحه‌ای و مرتب‌سازی:** فقط یک Feature وجود دارد (پایه Mock)؛ تست‌ها آماده‌اند و با داده واقعی فعال می‌شوند.
