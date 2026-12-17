# Validation Specification
## قواعد اعتبارسنجی ورودی و استاندارد خطا در Spatial GeoAI API تهران

**گام ۸ — Backend & Spatial API | نقش: Testing & Validation | نسخه: 1.1 (بازبینی‌شده)**
**مبنای بازبینی:** فایل `Validation_Specification.docx` نسخه 1.0، مورخ ۲۰ آبان ۱۴۰۵

> این نسخه، محتوای سند اصلی را به Markdown منتقل کرده و اصلاحات/ابهام‌های مهم را در بخش بعدی مشخص می‌کند. مواردی که به تصمیم تیم نیاز دارند، به‌عنوان «نیازمند تأیید» باقی مانده‌اند و به‌صورت قطعی تغییر داده نشده‌اند.

## ۰. اصلاحات و موارد هماهنگی مهم

### ۰-۱. اختلاف فهرست Endpointها با API Contract
- سند Validation، ۹ endpoint مخصوص Spatial GeoAI تهران را تعریف می‌کند: `/health`، `/neighborhoods`، `/services`، `/landcover`، `/context`، `/predict` و `/models` (با مسیرهای جزئی).
- API Contract قبلی پروژه، ۱۶ endpoint عمومی‌تر شامل `/layers`، `/features` و `/spatial/*` را تعریف کرده است.
- **اصلاح اجرایی:** هیچ‌یک از این دو فهرست را بدون تصمیم تیم جایگزین دیگری نکنید. فهرست نهایی باید در جلسه/PR مشترک API Contract و Validation تعیین شود؛ سپس تمام جدول‌های E، V، C و S بر اساس همان فهرست به‌روزرسانی شوند.
- تا زمان تصمیم، endpointهای این فایل صرفاً «فهرست پیشنهادی Validation» هستند.

### ۰-۲. یکسان‌سازی Envelope پاسخ خطا
- قرارداد قبلی API از الگوی `{success:false,error:{code,message,details}}` استفاده می‌کرد؛ سند Validation الگوی سطح‌بالای `{error,status,path,request_id,timestamp}` را تعریف کرده است.
- **اصلاح پیشنهادی برای هماهنگی:** ساختار سند Validation (شامل `status`، `path`، `request_id` و `timestamp`) حفظ شود و فیلد `success:false` نیز در ریشه اضافه شود تا با API Contract سازگار بماند. این تغییر تا تصویب مسئول API Contract، پیشنهاد است نه تصمیم قطعی.
- الگوی پیشنهادی یکپارچه:

```json
{
  "success": false,
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "One or more request parameters are invalid.",
    "details": []
  },
  "status": 422,
  "path": "/api/v1/context",
  "request_id": "<UUID>",
  "timestamp": "<ISO-8601 UTC>"
}
```

### ۰-۳. تفکیک روشن 400 و 422
- **422:** خطای یک فیلد/پارامتر (نوع، قالب، محدوده، enum، خالی بودن، تاریخ یا مختصات).
- **400:** خطای رابطه‌ای/ترکیبی بین پارامترها، query ناشناخته یا تکراری و JSON خراب.
- **413/414/415:** به‌ترتیب body بزرگ، URL طولانی و Content-Type نامعتبر؛ این موارد نباید به 400 یا 422 تبدیل شوند.
- **نکته اصلاحی:** bbox از نظر قالب/مقادیر نامعتبر 422 است؛ bbox همراه `neighborhood_id` در `/services` یک ترکیب نامعتبر و 400 است. استثنا: در `GET /layers/{layer_id}/features`، bbox نامعتبر با 400 `INVALID_BBOX` پاسخ داده می‌شود.

### ۰-۴. سلامت سرویس
- `/health` در صورت قطع DB باید 503 بدهد (طبق ماتریس سند)، نه پاسخ 200 که صرفاً وضعیت ناسالم را در body اعلام کند.
- لازم است در پیاده‌سازی مشخص شود health، liveness و readiness یک endpoint هستند یا جدا؛ این تصمیم در قرارداد نهایی ثبت شود.

### ۰-۵. نکات پیاده‌سازی که باید در قرارداد نهایی تثبیت شوند
- محدودیت URL برابر 2048 کاراکتر و body برابر 10KB نیازمند enforcement در لایه سرور/middleware است؛ صرف تعریف Pydantic کافی نیست.
- `lat/lon` در `/predict` در body هستند؛ `details[].location` برای آن‌ها باید `body` ثبت شود، نه `query`.
- محدوده تهران، فهرست `category` و `class`، taskها، تاریخ‌های موجود و حدهای عددی همچنان موقت‌اند و باید توسط نقش‌های مشخص‌شده تأیید شوند.
- برای خطاهای غیر Validation، `error.details` آرایه خالی باشد؛ در 422 تمام خطاهای فیلدی تا حد امکان یکجا گزارش شوند.

---

## متن اصلی سند (بازنویسی ساختاریافته)


## ۱. هدف و دامنه

این سند قواعد اعتبارسنجی ورودی‌ها، سناریوهای خطا، کد وضعیت HTTP و ساختار استاندارد پاسخ خطا را پیش از شروع پیاده‌سازی Backend تعریف می‌کند. تیم Backend باید این قواعد را در لایه schemas/Pydantic و exception handlerها پیاده کند؛ تیم تست (pytest) هم هر ردیف جدول‌ها را به‌عنوان یک test case به‌کار می‌برد.
دامنه: همهٔ endpointهای پیشنهادی (بخش ۳). در این مرحله فقط تعریف و مستندسازی انجام می‌شود و کدی نوشته نمی‌شود.

## ۲. فرض‌ها و تصمیم‌های کلیدی

چون قرارداد نهایی API هنوز آماده نیست، موارد زیر به‌عنوان تصمیم‌های پیشنهادی در این سند اعمال شده‌اند. موارد علامت‌دار «موقت» باید با مسئول API Contract یا مسئول Data Curation نهایی شوند (فهرست در بخش ۱۲).

| کد | موضوع | تصمیم | وضعیت |
| --- | --- | --- | --- |
| D1 | مسیر پایه و متد | /api/v1؛ همهٔ endpointهای خواندنی GET، و endpoint مدل POST /predict | پیشنهادی |
| D2 | سیستم مختصات | ورودی و خروجی فقط EPSG:4326؛ ترتیب در bbox و GeoJSON: lon, lat (استاندارد RFC 7946) | قطعی |
| D3 | محدوده مطالعه (Study Area) | تهران: lon 51.05 تا 51.75 و lat 35.50 تا 35.90 (قابل تنظیم با متغیر محیطی STUDY_AREA_BBOX) | موقت — تأیید Data Curation |
| D4 | قالب تاریخ | ISO 8601 فقط تاریخ: YYYY-MM-DD (UTC)؛ بازه مجاز: 2015-06-23 (آغاز Sentinel-2) تا امروز | موقت |
| D5 | سیاست 400 در برابر 422 | خطای یک پارامتر (نوع، قالب، محدوده، enum، خالی بودن) ← 422؛ خطای رابطهٔ بین چند پارامتر، پارامتر ناشناخته/تکراری و JSON خراب ← 400 | پیشنهادی |
| D6 | حالت سخت‌گیرانه (strict) | پارامتر query ناشناخته رد می‌شود (400)؛ فیلد اضافی در body هم رد می‌شود (422) | پیشنهادی |
| D7 | نتیجهٔ خالی | جستجوی مجموعه‌ای بدون نتیجه خطا نیست: 200 با features: []. فقط جستجوی منبع مشخص (id) یا نقطه (/context) بدون داده 404 می‌دهد | پیشنهادی |
| D8 | زبان پیام خطا | message و details[].message انگلیسی (برای clientها)؛ codeها ثابت و UPPER_SNAKE_CASE | پیشنهادی |


## ۳. فهرست Endpointها و پارامترهای ورودی


| شناسه | Endpoint | توضیح | پارامترهای ضروری | پارامترهای اختیاری |
| --- | --- | --- | --- | --- |
| E1 | GET /api/v1/health | سلامت سرویس و اتصال DB | — | — |
| E2 | GET /api/v1/neighborhoods | فهرست محله‌ها (FeatureCollection) | — | bbox, q, limit, offset, include_geometry, crs |
| E3 | GET /api/v1/neighborhoods/{neighborhood_id} | یک محله | neighborhood_id (path) | include_geometry, crs |
| E4 | GET /api/v1/services | خدمات شهری (OSM) | — | bbox, category, neighborhood_id, q, limit, offset, crs |
| E5 | GET /api/v1/services/nearby | جستجوی مکانی نزدیک یک نقطه | lat, lon | radius_m, category, limit, crs |
| E6 | GET /api/v1/landcover | پوشش زمین | — | bbox, class, date یا start_date+end_date, limit, offset, crs |
| E7 | GET /api/v1/context | خلاصهٔ مکانی یک نقطه (محله، landcover، NDVI/LST) | lat, lon | date |
| E8 | POST /api/v1/predict | پیش‌بینی GeoAI (از پیش محاسبه‌شده) | body: lat, lon, task | body: model_version, target_date |
| E9 | GET /api/v1/models | فهرست مدل‌ها/نسخه‌های موجود | — | — |

یادداشت: E3 به‌دلیل تفاوت مسیر و E9 برای اعتبارسنجی model_version اضافه شده‌اند تا شرط «حداقل ۸ endpoint» برقرار شود. نام و تعداد نهایی را مسئول API Contract مشخص می‌کند.

## ۴. قواعد عمومی نوع داده

پیش از اعمال قواعد هر پارامتر، مقدار خام ابتدا trim می‌شود (فاصلهٔ ابتدا/انتها حذف) و سپس با قواعد نوع زیر بررسی می‌شود:

| نوع | مقادیر پذیرفته‌شده | مقادیر ردشده | کد خطا |
| --- | --- | --- | --- |
| Integer | الگوی ^[+-]?[0-9]+$ در بازهٔ int32 (مثال: 20) | 10.5، 10.0، 1e2، abc، خالی، ارقام فارسی (۲۰)، فاصلهٔ داخلی (1 0)، عدد بزرگ‌تر از 2147483647 | INVALID_TYPE<br>EMPTY_VALUE |
| Float | الگوی ^[+-]?[0-9]+(\.[0-9]+)?$ با نقطهٔ اعشار، مقدار متناهی (مثال: 35.7) | 35,7 (ویرگول)، 35٫7 (ممیز فارسی)، ارقام فارسی، .5، 5.، 1e1، NaN، Infinity، 0x10، خالی | INVALID_TYPE<br>INVALID_FORMAT<br>EMPTY_VALUE |
| String | رشتهٔ UTF-8 (نرمال‌سازی NFC)، پس از trim حداقل ۱ کاراکتر، حداکثر ۱۰۰ کاراکتر مگر در جدول قواعد قید شده باشد | خالی یا فقط فاصله، کاراکتر کنترلی یا NULL (\x00)، طول بیش از حد مجاز | EMPTY_VALUE<br>INVALID_FORMAT<br>OUT_OF_RANGE |
| Enum (String) | دقیقاً یکی از مقادیر فهرست، با حروف کوچک (case-sensitive) | مقدار خارج از فهرست، حروف بزرگ (Hospital)، خالی | INVALID_ENUM_VALUE |
| Boolean | فقط true یا false (بدون حساسیت به حروف) | 1، 0، yes، no، on، off، t، خالی | INVALID_TYPE |
| Date | الگوی YYYY-MM-DD و تاریخ واقعی تقویم میلادی (بخش ۶) | هر قالب دیگر، تاریخ ناموجود، تاریخ خارج از بازه | INVALID_DATE_FORMAT<br>INVALID_DATE<br>DATE_OUT_OF_RANGE |


## ۵. قواعد اعتبارسنجی مختصات (Latitude / Longitude)

مختصات در سه لایه به‌ترتیب بررسی می‌شود و در اولین لایهٔ ناموفق، خطای همان لایه برگردانده می‌شود:

| لایه | قاعده | شرط نامعتبر | کد خطای جزئی |
| --- | --- | --- | --- |
| ۱. نوع/قالب | Float طبق بخش ۴ | غیرعددی، خالی، NaN/Infinity، ویرگول، ارقام فارسی | INVALID_TYPE / INVALID_FORMAT / EMPTY_VALUE |
| ۲. بازهٔ جهانی | -90 ≤ lat ≤ 90 و -180 ≤ lon ≤ 180 (مرزها شامل می‌شوند) | lat=90.0001، lat=-91، lon=180.5، lon=-200 | OUT_OF_RANGE |
| ۳. محدوده مطالعه | 35.50 ≤ lat ≤ 35.90 و 51.05 ≤ lon ≤ 51.75 (D3) | مختصات معتبر جهانی ولی خارج از تهران، مثلاً lat=48.85&lon=2.35 (پاریس) | OUT_OF_STUDY_AREA |

قواعد تکمیلی:
lat و lon هر دو ضروری‌اند؛ نبودن یکی، خطای MISSING_REQUIRED_PARAMETER برای همان پارامتر می‌دهد (و اگر هر دو نباشند، دو خطا در details).
تشخیص جابه‌جایی lat/lon: اگر مختصات خارج از محدوده مطالعه باشد ولی با جابه‌جا کردن lat و lon داخل محدوده قرار بگیرد (مثلاً lat=51.4&lon=35.7)، در details[].hint عبارت «lat and lon may be swapped» اضافه شود.
دقت: مقدار با هر تعداد رقم اعشار پذیرفته می‌شود؛ ولی در پاسخ و لاگ به حداکثر ۷ رقم اعشار گرد می‌شود.
برای bbox: قالب minLon,minLat,maxLon,maxLat، دقیقاً ۴ عدد بدون فاصله، minLon < maxLon و minLat < maxLat، هر مقدار در بازهٔ جهانی، و bbox باید با محدوده مطالعه اشتراک داشته باشد (اشتراک جزئی مجاز است).
نمونه‌ها:

| درخواست | نتیجه | علت |
| --- | --- | --- |
| /context?lat=35.7000&lon=51.4000 | معتبر | داخل محدوده مطالعه |
| /context?lat=35.5&lon=51.05 | معتبر | مرز محدوده مطالعه (شامل) |
| /context?lat=35.7 | 422 | lon ضروری است (MISSING_REQUIRED_PARAMETER) |
| /context?lat=35,7&lon=51.4 | 422 | ویرگول به‌جای نقطهٔ اعشار (INVALID_FORMAT) |
| /context?lat=95&lon=51.4 | 422 | lat خارج از ±90 (OUT_OF_RANGE) |
| /context?lat=51.4&lon=35.7 | 422 | خارج از محدوده مطالعه + hint جابه‌جایی (OUT_OF_STUDY_AREA) |
| /context?lat=NaN&lon=51.4 | 422 | مقدار غیرمتناهی (INVALID_TYPE) |
| /services?bbox=51.3,35.6,51.2,35.7 | 422 | minLon > maxLon (INVALID_BBOX) |
| /services?bbox=51.3,35.6,51.4 | 422 | فقط ۳ مقدار (INVALID_BBOX) |


## ۶. قواعد اعتبارسنجی تاریخ

قالب پذیرفته‌شده فقط YYYY-MM-DD است (چهار رقم سال، دو رقم ماه، دو رقم روز، با خط تیره، ارقام لاتین).
تاریخ باید در تقویم میلادی واقعاً وجود داشته باشد (سال کبیسه رعایت شود).
بازهٔ مجاز: 2015-06-23 ≤ date ≤ امروز (UTC). تاریخ آینده پذیرفته نمی‌شود.
تاریخ شمسی (مثل 1405-08-20) پشتیبانی نمی‌شود؛ چون سال آن کمتر از حداقل مجاز است با DATE_OUT_OF_RANGE رد می‌شود و پیام باید یادآوری کند که فقط تقویم میلادی پذیرفته می‌شود.
datetime (مثل 2025-03-21T10:00:00Z) در این نسخه پذیرفته نمی‌شود؛ فقط تاریخ.
بازهٔ زمانی: start_date ≤ end_date؛ طول بازه حداکثر ۳۶۶ روز (موقت)؛ می‌توان فقط یکی از دو مقدار را داد (بازهٔ باز: فقط start ← تا امروز؛ فقط end ← از حداقل مجاز).
date همزمان با start_date/end_date ممنوع است (بخش ۸).

| ورودی | نتیجه | کد خطای جزئی | علت |
| --- | --- | --- | --- |
| 2025-03-21 | معتبر | — | — |
| 2024-02-29 | معتبر | — | سال کبیسه |
| 2025/03/21 | 422 | INVALID_DATE_FORMAT | جداکننده اشتباه |
| 21-03-2025 | 422 | INVALID_DATE_FORMAT | ترتیب روز-ماه-سال |
| 2025-3-21 | 422 | INVALID_DATE_FORMAT | ماه و روز بدون صفر پیشین |
| 20250321 | 422 | INVALID_DATE_FORMAT | بدون جداکننده |
| 2025-03-21T10:00:00Z | 422 | INVALID_DATE_FORMAT | datetime پذیرفته نیست |
| 2025-02-30 | 422 | INVALID_DATE | روز ناموجود در ماه |
| 2023-02-29 | 422 | INVALID_DATE | سال کبیسه نیست |
| 2025-13-01 | 422 | INVALID_DATE | ماه نامعتبر |
| 2010-01-01 | 422 | DATE_OUT_OF_RANGE | قبل از 2015-06-23 |
| 2030-01-01 | 422 | DATE_OUT_OF_RANGE | تاریخ آینده |
| 1405-08-20 | 422 | DATE_OUT_OF_RANGE | تاریخ شمسی پشتیبانی نمی‌شود |
| (خالی) | 422 | EMPTY_VALUE | date= بدون مقدار |


## ۷. جدول Validation Rules (به‌تفکیک پارامتر)

اختصارها: Q = query، P = path، B = body. «موقت» یعنی مقدار نهایی باید توسط Data Curation/Contract تأیید شود.

| ID | Endpoint | پارامتر | محل | نوع | ضروری؟ | محدودهٔ مجاز / پیش‌فرض | شرایط نامعتبر | کد خطای جزئی |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| V01 | E5, E7, E8 | lat | Q / B | Float | ضروری | -90..90 و در محدوده مطالعه 35.50..35.90 (بخش ۵) | غیرعددی، خالی، NaN/Inf، ویرگول، خارج از بازه، خارج از تهران | MISSING_REQUIRED_PARAMETER<br>INVALID_TYPE<br>OUT_OF_RANGE<br>OUT_OF_STUDY_AREA |
| V02 | E5, E7, E8 | lon | Q / B | Float | ضروری | -180..180 و در محدوده مطالعه 51.05..51.75 | مانند V01 | مانند V01 |
| V03 | E5 | radius_m | Q | Float | اختیاری | پیش‌فرض 500؛ 1 ≤ r ≤ 5000 (متر) | صفر، منفی، بیش از 5000، غیرعددی، NaN | INVALID_TYPE<br>OUT_OF_RANGE |
| V04 | E2, E4, E6 | bbox | Q | String (۴ Float) | اختیاری | minLon,minLat,maxLon,maxLat در EPSG:4326؛ min < max؛ اشتراک با محدوده مطالعه | تعداد مقدار ≠ ۴، غیرعددی، فاصله/مقدار خالی، خارج از ±180/±90، min ≥ max، بدون اشتراک | INVALID_BBOX<br>OUT_OF_RANGE<br>OUT_OF_STUDY_AREA |
| V05 | E2, E4, E5, E6 | limit | Q | Integer | اختیاری | پیش‌فرض 20؛ 1..100 | 0، منفی، بیش از 100، اعشاری، غیرعددی، خالی | INVALID_TYPE<br>OUT_OF_RANGE |
| V06 | E2, E4, E6 | offset | Q | Integer | اختیاری | پیش‌فرض 0؛ 0..100000 | منفی، بیش از 100000، اعشاری، غیرعددی، خالی | INVALID_TYPE<br>OUT_OF_RANGE |
| V07 | E3 | neighborhood_id | P | Integer | ضروری | 1..2147483647 | غیرعددی، 0، منفی، اعشاری، بزرگ‌تر از int32 | INVALID_TYPE<br>OUT_OF_RANGE |
| V08 | E4 | neighborhood_id | Q | Integer | اختیاری | 1..2147483647؛ همراه bbox ممنوع | مانند V07؛ ارسال همزمان با bbox ← ۴۰۰ | INVALID_TYPE<br>OUT_OF_RANGE |
| V09 | E2, E4 | q | Q | String | اختیاری | ۲ تا ۱۰۰ کاراکتر پس از trim؛ حرف فارسی/لاتین، رقم، فاصله، نیم‌فاصله، - _ . ( ) | خالی/فقط فاصله، کمتر از ۲ یا بیشتر از ۱۰۰ کاراکتر، کاراکتر کنترلی، نویسه‌های ویژهٔ SQL مثل ; و ' (فقط به‌عنوان مقدار ردشده؛ امنیت اصلی با parameterized query است) | EMPTY_VALUE<br>OUT_OF_RANGE<br>INVALID_FORMAT |
| V10 | E4, E5 | category | Q | Enum | اختیاری | موقت: hospital, clinic, pharmacy, school, university, fire_station, police_station, park, metro_station, bus_station | خالی، خارج از فهرست، حروف بزرگ | INVALID_ENUM_VALUE |
| V11 | E6 | class | Q | Enum | اختیاری | موقت: water, vegetation, built_up, bare_soil, agriculture (بر اساس metadata لایه) | خالی، خارج از فهرست، حروف بزرگ | INVALID_ENUM_VALUE |
| V12 | E6, E7 | date | Q | Date | اختیاری | YYYY-MM-DD؛ 2015-06-23..امروز | بخش ۶ | INVALID_DATE_FORMAT<br>INVALID_DATE<br>DATE_OUT_OF_RANGE |
| V13 | E6 | start_date | Q | Date | اختیاری | مانند V12؛ ≤ end_date | بخش ۶؛ start > end ← ۴۰۰ | مانند V12 |
| V14 | E6 | end_date | Q | Date | اختیاری | مانند V12؛ ≥ start_date؛ طول بازه ≤ 366 روز | بخش ۶؛ بازهٔ طولانی‌تر ← ۴۰۰ | مانند V12 |
| V15 | E2, E3 | include_geometry | Q | Boolean | اختیاری | پیش‌فرض true؛ فقط true/false | 1, 0, yes, no، خالی | INVALID_TYPE |
| V16 | E2–E6 | crs | Q | Enum | اختیاری | پیش‌فرض و تنها مقدار مجاز: EPSG:4326 | هر CRS دیگر (EPSG:3857, EPSG:32639)، خالی | UNSUPPORTED_CRS |
| V17 | E8 | task | B | Enum | ضروری | موقت: flood_risk, landcover_change | نبود، خالی، خارج از فهرست | MISSING_REQUIRED_PARAMETER<br>INVALID_ENUM_VALUE |
| V18 | E8 | model_version | B | String | اختیاری | الگوی ^v[0-9]+\.[0-9]+\.[0-9]+$ و موجود در E9؛ پیش‌فرض: آخرین نسخهٔ پایدار | الگوی اشتباه (1.0)، نسخهٔ ناموجود، خالی | INVALID_FORMAT<br>INVALID_ENUM_VALUE |
| V19 | E8 | target_date | B | Date | اختیاری | مانند V12 | بخش ۶ | مانند V12 |
| V20 | E8 | (کل body) | B | JSON object | ضروری | Content-Type: application/json؛ UTF-8؛ حداکثر 10 KB؛ فقط فیلدهای تعریف‌شده | JSON ناقص، body خالی، آرایه یا null به‌جای شیء، Content-Type اشتباه، بیش از 10 KB، فیلد ناشناخته | MALFORMED_JSON<br>UNKNOWN_FIELD<br>(۴۱۵ / ۴۱۳) |
| V21 | E1, E9 | (هیچ) | — | — | — | هیچ پارامتری پذیرفته نمی‌شود | هر پارامتر query | UNKNOWN_PARAMETER |
| V22 | همه | (کل query string) | Q | — | — | طول کل URL ≤ 2048 کاراکتر؛ هر پارامتر فقط یک‌بار | URL طولانی‌تر؛ پارامتر تکراری (limit=5&limit=10) | DUPLICATE_PARAMETER<br>(۴۱۴ در صورت طول زیاد) |


## ۸. قواعد ترکیب پارامترها


| ID | ترکیب | رفتار | HTTP | کد خطا |
| --- | --- | --- | --- | --- |
| C1 | date همراه با start_date یا end_date (E6) | رد؛ فقط یکی از دو شیوه مجاز است | 400 | INVALID_PARAMETER_COMBINATION |
| C2 | start_date > end_date (E6) | رد | 400 | INVALID_PARAMETER_COMBINATION |
| C3 | طول بازهٔ start_date..end_date بیش از ۳۶۶ روز | رد | 400 | INVALID_PARAMETER_COMBINATION |
| C4 | neighborhood_id همراه با bbox (E4) | رد؛ دو فیلتر مکانی همزمان ممنوع | 400 | INVALID_PARAMETER_COMBINATION |
| C5 | ارسال lat/lon به endpointی که آن را نمی‌پذیرد (E2, E3, E4, E6) یا bbox به E5/E7 | رد به‌عنوان پارامتر ناشناخته | 400 | UNKNOWN_PARAMETER |
| C6 | هر پارامتر query ناشناخته، مثلاً limt=5 | رد؛ نام پارامتر در details و در صورت امکان پیشنهاد نام نزدیک (did you mean 'limit'?) | 400 | UNKNOWN_PARAMETER |
| C7 | پارامتر تکراری (limit=5&limit=10) | رد | 400 | DUPLICATE_PARAMETER |
| C8 | offset بدون limit | مجاز؛ limit مقدار پیش‌فرض می‌گیرد | 200 | — |
| C9 | offset بزرگ‌تر از تعداد کل نتایج | خطا نیست؛ features: [] و meta.total درست | 200 | — |
| C10 | فیلد ناشناخته در body (E8) | رد | 422 | UNKNOWN_FIELD |


## ۹. سیاست کد وضعیت HTTP


| کد | نام | کاربرد در این پروژه | تولید توسط |
| --- | --- | --- | --- |
| 200 | OK | موفق، از جمله نتیجهٔ خالی در جستجوی مجموعه‌ای | Router |
| 400 | Bad Request | JSON خراب، پارامتر ناشناخته/تکراری، ترکیب نامعتبر چند پارامتر | Dependency / middleware |
| 401 / 403 | Unauthorized / Forbidden | فقط در صورت فعال‌بودن API key (اختیاری در این گام) | Auth dependency |
| 404 | Not Found | id ناموجود، مسیر ناموجود، نقطهٔ بدون داده، پیش‌بینی ناموجود | Router / service |
| 405 | Method Not Allowed | مثلاً POST /neighborhoods | Framework |
| 413 | Payload Too Large | body بزرگ‌تر از 10 KB (و در صورت upload، فایل بزرگ‌تر از حد مجاز) | Middleware |
| 414 | URI Too Long | URL بیش از 2048 کاراکتر | Server / middleware |
| 415 | Unsupported Media Type | Content-Type غیر از application/json در POST | Dependency |
| 422 | Unprocessable Entity | خطای اعتبارسنجی یک پارامتر/فیلد (نوع، قالب، محدوده، enum، خالی، تاریخ، مختصات، محدوده مطالعه) | Pydantic → exception handler |
| 429 | Too Many Requests | نرخ درخواست بیش از حد (در صورت پیاده‌سازی rate limit) + هدر Retry-After | Middleware |
| 500 | Internal Server Error | خطای پیش‌بینی‌نشده، ژئومتری نامعتبر از DB، خطای inference | Global exception handler |
| 503 | Service Unavailable | DB یا مدل در دسترس نیست (+ Retry-After در صورت امکان) | Service layer |
| 504 | Gateway Timeout | timeout کوئری مکانی بیش از حد مجاز (مثلاً 10 ثانیه) | Service layer |


## ۱۰. ساختار استاندارد پاسخ خطا (Error Response)

همهٔ endpointها در هر خطا باید دقیقاً این ساختار JSON را با Content-Type: application/json برگردانند:

```json
{
"error": {
"code": "VALIDATION_ERROR",
"message": "One or more request parameters are invalid.",
"details": [
{
"field": "lat",
"location": "query",
"code": "OUT_OF_RANGE",
"message": "lat must be between -90 and 90.",
"received": "95",
"constraint": "-90 <= lat <= 90"
}
]
},
"status": 422,
"path": "/api/v1/context",
"request_id": "7f3c2a9e-5b1d-4c58-9a0e-2d6f8b4c1e11",
"timestamp": "2026-11-11T10:20:30Z"
}
```

| فیلد | نوع | ضروری | توضیح |
| --- | --- | --- | --- |
| error.code | String | بله | کد ثابت سطح بالا، UPPER_SNAKE_CASE (فهرست در جدول ۱۱). برای ۴۲۲ همیشه VALIDATION_ERROR |
| error.message | String | بله | خلاصهٔ قابل‌فهم برای انسان، انگلیسی |
| error.details | Array | بله | همیشه آرایه است؛ برای خطاهای غیراعتبارسنجی []. تمام خطاهای اعتبارسنجی با هم گزارش شوند، نه فقط اولین خطا |
| details[].field | String | بله | نام پارامتر/فیلد؛ برای فیلد تو در تو با نقطه (body.lat) |
| details[].location | String | بله | یکی از query ، path ، body ، header |
| details[].code | String | بله | کد جزئی (مثل OUT_OF_RANGE) |
| details[].message | String | بله | توضیح خطای همان فیلد |
| details[].received | String | خیر | مقدار دریافتی، حداکثر ۶۴ کاراکتر و escape‌شده؛ برای هدرها/اطلاعات حساس هرگز |
| details[].constraint | String | خیر | قید نقض‌شده (بازه، الگو، فهرست مقادیر مجاز allowed_values) |
| details[].hint | String | خیر | راهنمای اصلاح (مثل جابه‌جایی lat/lon، یا did you mean) |
| status | Integer | بله | همان کد وضعیت HTTP |
| path | String | بله | مسیر درخواست، بدون query string |
| request_id | String (UUID) | بله | شناسهٔ یکتا؛ در هدر X-Request-ID و لاگ هم ثبت شود |
| timestamp | String | بله | زمان UTC با قالب ISO 8601 |

قواعد ثابت برای همهٔ خطاها:
برای خطای ۵۰۰ و ۵۰۳ هرگز stack trace، متن SQL، مسیر فایل، نام جدول یا credential در پاسخ نیاید؛ جزئیات فقط در لاگ (با همان request_id) ثبت شود و details خالی بماند.
در received مقدار خام ورودی بدون پردازش HTML/SQL echo نشود (فقط رشتهٔ escape‌شده و کوتاه‌شده).
پاسخ‌های موفق از قالب GeoJSON FeatureCollection پیروی می‌کنند؛ هیچ‌گاه همان قالب خطا را با کد ۲۰۰ برنگردانید.
نمونهٔ خطای ترکیب پارامترها (۴۰۰) و خطای سرور (۵۰۰):

```json
{
"error": {
"code": "INVALID_PARAMETER_COMBINATION",
"message": "Use either date or start_date/end_date, not both.",
"details": [ { "field": "date", "location": "query", "code": "CONFLICTS_WITH", "message": "Conflicts with start_date." } ]
},
"status": 400, "path": "/api/v1/landcover", "request_id": "…", "timestamp": "…"
}
```

```json
{
"error": { "code": "INTERNAL_SERVER_ERROR", "message": "An unexpected error occurred. Quote request_id when reporting.", "details": [] },
"status": 500, "path": "/api/v1/context", "request_id": "…", "timestamp": "…"
}
```

## ۱۱. جدول Error Scenarios

پیام‌ها پیشنهادی‌اند و می‌توانند در پیاده‌سازی کمی تغییر کنند؛ اما error.code، details[].code و کد HTTP باید ثابت بمانند (تست‌ها روی آن‌ها بنا می‌شوند).

| ID | سناریو | علت وقوع | HTTP | error.code / details[].code | پاسخ/پیام پیشنهادی |
| --- | --- | --- | --- | --- | --- |
| S01 | پارامتر ضروری ناقص | نبود lat یا lon یا task | 422 | VALIDATION_ERROR /<br>MISSING_REQUIRED_PARAMETER | Field 'lat' is required. |
| S02 | نوع داده نادرست | lat=abc، limit=ten، include_geometry=yes | 422 | VALIDATION_ERROR /<br>INVALID_TYPE | lat must be a decimal number. |
| S03 | قالب عدد نامعتبر | 35,7، ارقام فارسی، 1e1 | 422 | VALIDATION_ERROR /<br>INVALID_FORMAT | Use '.' as decimal separator and Latin digits. |
| S04 | مقدار غیرمتناهی | NaN، Infinity | 422 | VALIDATION_ERROR /<br>INVALID_TYPE | lat must be a finite number. |
| S05 | مقدار خارج از بازهٔ جهانی | lat=95، lon=-200 | 422 | VALIDATION_ERROR /<br>OUT_OF_RANGE | lat must be between -90 and 90. |
| S06 | نقطه خارج از محدوده مطالعه | مختصات جهانی معتبر ولی خارج از تهران یا جابه‌جایی lat/lon | 422 | VALIDATION_ERROR /<br>OUT_OF_STUDY_AREA | Location is outside the Tehran study area. |
| S07 | قالب تاریخ نادرست | 2025/03/21، 20250321، datetime | 422 | VALIDATION_ERROR /<br>INVALID_DATE_FORMAT | date must be in YYYY-MM-DD format. |
| S08 | تاریخ ناموجود | 2025-02-30، ماه 13 | 422 | VALIDATION_ERROR /<br>INVALID_DATE | date is not a valid calendar date. |
| S09 | تاریخ خارج از بازه | قبل از 2015-06-23، آینده، تاریخ شمسی | 422 | VALIDATION_ERROR /<br>DATE_OUT_OF_RANGE | date must be between 2015-06-23 and today (UTC). |
| S10 | bbox نامعتبر | تعداد ≠ ۴، غیرعددی، min ≥ max | 422 | VALIDATION_ERROR /<br>INVALID_BBOX | bbox must be minLon,minLat,maxLon,maxLat with min < max. |
| S11 | bbox بدون اشتراک با تهران | bbox کاملاً بیرون محدوده مطالعه | 422 | VALIDATION_ERROR /<br>OUT_OF_STUDY_AREA | bbox does not intersect the study area. |
| S12 | عدد خارج از بازه | limit=0/101، offset=-1، radius_m=6000 | 422 | VALIDATION_ERROR /<br>OUT_OF_RANGE | limit must be between 1 and 100. |
| S13 | رشتهٔ خالی | q=، category=، date= | 422 | VALIDATION_ERROR /<br>EMPTY_VALUE | q must not be empty. |
| S14 | مقدار enum نامعتبر | category=xyz، class=Water | 422 | VALIDATION_ERROR /<br>INVALID_ENUM_VALUE | category must be one of: hospital, clinic, … |
| S15 | CRS پشتیبانی‌نشده | crs=EPSG:3857 | 422 | VALIDATION_ERROR /<br>UNSUPPORTED_CRS | Only EPSG:4326 is supported. |
| S16 | شناسهٔ نامعتبر | /neighborhoods/abc، /0، /-5 | 422 | VALIDATION_ERROR /<br>INVALID_TYPE یا OUT_OF_RANGE | neighborhood_id must be a positive integer. |
| S17 | فیلد ناشناخته در body | فیلدی خارج از schema در POST /predict | 422 | VALIDATION_ERROR /<br>UNKNOWN_FIELD | Unknown field 'foo'. |
| S18 | ترکیب نامعتبر پارامترها | date+start_date، start_date > end_date، neighborhood_id+bbox | 400 | INVALID_PARAMETER_COMBINATION | Use either date or start_date/end_date, not both. |
| S19 | پارامتر query ناشناخته | limt=5، lat در /neighborhoods | 400 | UNKNOWN_PARAMETER | Unknown parameter 'limt'. Did you mean 'limit'? |
| S20 | پارامتر تکراری | limit=5&limit=10 | 400 | DUPLICATE_PARAMETER | Parameter 'limit' was provided more than once. |
| S21 | JSON خراب | body ناقص یا syntax نامعتبر | 400 | MALFORMED_JSON | Request body is not valid JSON. |
| S22 | body خالی یا نوع اشتباه | POST بدون body، آرایه یا null | 422 | VALIDATION_ERROR /<br>MISSING_REQUIRED_PARAMETER | Request body must be a JSON object. |
| S23 | Content-Type نادرست | POST با text/plain | 415 | UNSUPPORTED_MEDIA_TYPE | Content-Type must be application/json. |
| S24 | body بیش از حد بزرگ | بیش از 10 KB | 413 | PAYLOAD_TOO_LARGE | Request body exceeds 10 KB. |
| S25 | URL بیش از حد طولانی | بیش از 2048 کاراکتر | 414 | URI_TOO_LONG | Request URL is too long. |
| S26 | منبع ناموجود | /neighborhoods/999999 (id معتبر ولی بدون رکورد) | 404 | RESOURCE_NOT_FOUND | Neighborhood 999999 was not found. |
| S27 | نقطه بدون داده | نقطه داخل محدودهٔ مطالعه ولی خارج از هر polygon محله/لایه | 404 | NO_DATA_FOR_LOCATION | No data available for the given location. |
| S28 | پیش‌بینی ناموجود | برای ترکیب task/model_version/target_date خروجی از پیش محاسبه‌شده نیست | 404 | PREDICTION_NOT_AVAILABLE | No precomputed prediction for the given inputs. |
| S29 | مسیر ناموجود | /api/v1/neigbourhoods | 404 | ROUTE_NOT_FOUND | The requested path does not exist. |
| S30 | متد غیرمجاز | DELETE /neighborhoods | 405 | METHOD_NOT_ALLOWED | Method DELETE is not allowed on this path. |
| S31 | احراز هویت (اختیاری) | API key نبود/نامعتبر | 401 / 403 | UNAUTHORIZED / FORBIDDEN | Missing or invalid API key. |
| S32 | نرخ درخواست زیاد (اختیاری) | عبور از rate limit | 429 | RATE_LIMIT_EXCEEDED | Too many requests. Retry after N seconds. |
| S33 | خطای پیش‌بینی‌نشده | exception مدیریت‌نشده، ژئومتری خراب از DB | 500 | INTERNAL_SERVER_ERROR | An unexpected error occurred. Quote request_id when reporting. |
| S34 | پایگاه داده در دسترس نیست | قطع اتصال PostGIS یا پر بودن connection pool | 503 | SERVICE_UNAVAILABLE | Database is temporarily unavailable. |
| S35 | مدل در دسترس نیست | فایل مدل/خروجی پیش‌بینی بارگذاری نشده | 503 | MODEL_UNAVAILABLE | Model is temporarily unavailable. |
| S36 | Timeout کوئری | کوئری مکانی بیش از حد مجاز طول کشید | 504 | QUERY_TIMEOUT | Query exceeded the time limit. Narrow your filters. |


## ۱۱-۱. ماتریس سناریوهای خطا به‌تفکیک Endpoint


| Endpoint | سناریوهای قابل وقوع | نکتهٔ ویژه |
| --- | --- | --- |
| E1 /health | S19, S29, S30, S33, S34 | در قطع DB باید 503 بدهد (نه 200 با وضعیت ناسالم) تا health-check داکر درست کار کند |
| E2 /neighborhoods | S02, S03, S05, S10–S15, S19, S20, S33, S34, S36 | نتیجهٔ خالی ← 200 |
| E3 /neighborhoods/{id} | S02, S14 (include_geometry), S16, S26, S33, S34 | id معتبر بدون رکورد ← 404 |
| E4 /services | S02, S10–S15, S18 (id+bbox), S19, S20, S33, S34, S36 | نتیجهٔ خالی ← 200 |
| E5 /services/nearby | S01–S06, S12–S15, S19, S20, S33, S34, S36 | lat/lon ضروری؛ بدون نتیجه در شعاع ← 200 خالی |
| E6 /landcover | S07–S15, S18, S19, S20, S33, S34, S36 | تاریخی که داده ندارد ← 200 خالی (نه خطا) |
| E7 /context | S01–S09, S19, S20, S27, S33, S34 | نقطه بدون polygon ← 404 NO_DATA_FOR_LOCATION |
| E8 /predict | S01–S09, S14, S17, S21–S24, S28, S31, S32, S33, S35 | بیشترین قواعد اعتبارسنجی؛ منبع اصلی تست‌های body |
| E9 /models | S19, S29, S30, S33, S35 | — |


## ۱۱-۲. آپلود فایل (فقط در صورت پیاده‌سازی، Task 10 راهنمای گام)

در فهرست فعلی endpointها آپلود وجود ندارد. اگر راستر/تصویر آپلود اضافه شد، قواعد حداقلی زیر اعمال شود:

| قاعده | مقدار | خطا |
| --- | --- | --- |
| نوع فایل | فقط image/tiff (GeoTIFF)، image/png، image/jpeg؛ بررسی magic bytes، نه فقط پسوند | 415 UNSUPPORTED_MEDIA_TYPE |
| حداکثر اندازه | 10 MB (موقت) | 413 PAYLOAD_TOO_LARGE |
| نام فایل | نام اصلی استفاده نشود؛ نام تصادفی (UUID) و حذف path-traversal (../) | 422 INVALID_FORMAT |
| مدیریت موقت | ذخیره در پوشهٔ temp و حذف پس از پردازش (حتی در صورت خطا) | — |
| فایل خراب/CRS نامعتبر | عدم امکان خواندن فایل یا CRS غیر از EPSG:4326 | 422 INVALID_FORMAT / UNSUPPORTED_CRS |


## ۱۲. موارد نیازمند هماهنگی و تأیید


| ID | موضوع | مسئول تأیید | اثر بر این سند |
| --- | --- | --- | --- |
| O1 | فهرست نهایی endpointها، نام پارامترها (مثلاً class یا landcover_class به‌دلیل کلمهٔ رزرو Python — در FastAPI با alias) و متد /predict | API Contract | بخش ۳ و ۷ |
| O2 | مرز نهایی محدوده مطالعه (D3) بر اساس مرز محله‌ها/لایهٔ مرجع | Data Curation | بخش ۵ و V01–V04 |
| O3 | فهرست نهایی category (از Geofabrik/OSM) و class (از metadata لایهٔ landcover) | Data Curation / Resources | V10, V11 |
| O4 | مقادیر task و model_version و اینکه خروجی کدام تاریخ‌ها از پیش محاسبه شده‌اند | GeoAI / API Contract | V17–V19, S28 |
| O5 | بازهٔ تاریخ مجاز هر لایه (حداقل تاریخ 2015-06-23 فرض شده؛ ممکن است برای هر لایه متفاوت باشد) | Data Curation | بخش ۶ |
| O6 | نیاز به احراز هویت/rate limit و آپلود فایل | Backend / API Contract | S31, S32, بخش ۱۱-۲ |
| O7 | پذیرش datetime یا تقویم شمسی در نسخه‌های بعد | API Contract | بخش ۶ |
| O8 | حدهای عددی (limit=100، radius=5000m، body=10KB، بازه=366 روز، timeout=10s) پس از ارزیابی عملکرد نهایی شوند | Analysis / Backend | V03, V05, V06, C3 |


## ۱۳. جمع‌بندی و معیار تکمیل

همهٔ پارامترهای ۹ endpoint بررسی و قواعد هر یک در جدول Validation Rules (V01–V22) ثبت شده است.
قواعد مختصات (بخش ۵)، تاریخ (بخش ۶) و نوع داده (بخش ۴) جداگانه مستند شده‌اند.
۳۶ سناریوی خطا با کد HTTP و پاسخ پیشنهادی در جدول Error Scenarios و ماتریس endpoint تعریف شده‌اند.
ساختار استاندارد Error Response (بخش ۱۰) برای استفادهٔ مستقیم در exception handlerهای Backend آماده است.
موارد وابسته به دیگر نقش‌ها در بخش ۱۲ فهرست شده و پس از تأیید، فقط مقادیر همان ردیف‌ها به‌روزرسانی می‌شود.

---

## وضعیت این نسخه
- محتوای قواعد و جدول‌های Validation از فایل اصلی منتقل شده است.
- اختلاف Endpointها و قالب Error Response آشکار و برای تصمیم‌گیری ثبت شده‌اند؛ این نسخه به‌تنهایی جایگزین تأیید API Contract نیست.
- پیش از شروع پیاده‌سازی، O1 تا O8 و موارد بخش ۰ باید با نقش‌های مسئول تعیین تکلیف شوند.
