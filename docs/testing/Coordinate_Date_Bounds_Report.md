# گزارش Bounds مختصات، bbox و تاریخ

_تولیدشده خودکار در 2026-12-20 08:29 UTC._

## ۱. قواعد مرجع

| مورد | قاعده | منبع |
|---|---|---|
| lat | −90 ≤ lat ≤ 90 (مرزها شامل) | Contract §2.11 · RFC 7946 |
| lng | −180 ≤ lng ≤ 180 (مرزها شامل) | Contract §2.11 · RFC 7946 |
| ترتیب مختصات | `[longitude, latitude]` | RFC 7946 §3.1.1 |
| radius | 0 < radius ≤ 50000 متر | Contract §2.11 |
| k (nearest) | 1 ≤ k ≤ 50 | Contract §2.12 |
| bbox | `minLng,minLat,maxLng,maxLat`؛ ۴ عدد؛ min ≤ max؛ داخل بازه جهانی؛ خطا ← 400 `INVALID_BBOX` | Contract §2.6 / §4.2 |
| محدوده مطالعه (موقت) | 35.50 ≤ lat ≤ 35.90 و 51.05 ≤ lon ≤ 51.75 | Validation Spec D3 (نیازمند تأیید Data Curation) |
| date | `YYYY-MM-DD`، تقویم میلادی واقعی، از 2015-06-23 تا امروز (UTC)؛ خطا ← 422 | Validation Spec §6 (موقت) |
| بازه زمانی | start ≤ end و حداکثر ۳۶۶ روز؛ خطا ← 400 | Validation Spec C1–C3 (موقت) |

## ۲. نتایج بررسی مختصات
| ID | شرح | درخواست | انتظار | واقعی | نتیجه |
|---|---|---|---|---|---|
| COORD-01 | valid point in Tehran | `GET /spatial/nearby?lat=35.7&lng=51.4&radius=500` | 200 | 200 | ✅ |
| COORD-02 | lower global bound (-90,-180) is inclusive | `GET /spatial/nearby?lat=-90&lng=-180&radius=1` | 200 | 200 | ✅ |
| COORD-03 | upper global bound (90,180) is inclusive | `GET /spatial/nearby?lat=90&lng=180&radius=1` | 200 | 200 | ✅ |
| COORD-04 | Tehran study-area SW corner (35.5, 51.05) | `GET /spatial/nearby?lat=35.5&lng=51.05&radius=500` | 200 | 200 | ✅ |
| COORD-05 | lat just above 90 | `GET /spatial/nearby?lat=90.0001&lng=51.4&radius=500` | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| COORD-06 | lat just below -90 | `GET /spatial/nearby?lat=-90.0001&lng=51.4&radius=500` | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| COORD-07 | lng just above 180 | `GET /spatial/nearby?lat=35.7&lng=180.0001&radius=500` | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| COORD-08 | lng just below -180 | `GET /spatial/nearby?lat=35.7&lng=-180.0001&radius=500` | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| COORD-09 | lat=95 | `GET /spatial/nearby?lat=95&lng=51.4&radius=500` | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| COORD-10 | lat is not a number | `GET /spatial/nearby?lat=abc&lng=51.4&radius=500` | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| COORD-11 | lng is not a number | `GET /spatial/nearby?lat=35.7&lng=abc&radius=500` | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| COORD-12 | lat empty | `GET /spatial/nearby?lat=&lng=51.4&radius=500` | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| COORD-13 | comma as decimal separator (35,7) | `GET /spatial/nearby?lat=35,7&lng=51.4&radius=500` | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| COORD-14 | lat=NaN | `GET /spatial/nearby?lat=NaN&lng=51.4&radius=500` | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| COORD-15 | lat=Infinity | `GET /spatial/nearby?lat=Infinity&lng=51.4&radius=500` | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| COORD-16 | Persian digits in lat | `GET /spatial/nearby?lat=%DB%B3%DB%B5.%DB%B7&lng=51.4&radius=500` | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| COORD-17 | lat missing | `GET /spatial/nearby?lng=51.4&radius=500` | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| COORD-18 | lng missing | `GET /spatial/nearby?lat=35.7&radius=500` | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| COORD-19 | radius missing | `GET /spatial/nearby?lat=35.7&lng=51.4` | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| COORD-20 | radius = 0 | `GET /spatial/nearby?lat=35.7&lng=51.4&radius=0` | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| COORD-21 | radius negative | `GET /spatial/nearby?lat=35.7&lng=51.4&radius=-5` | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| COORD-22 | radius above 50000 m | `GET /spatial/nearby?lat=35.7&lng=51.4&radius=50001` | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| COORD-23 | radius = 50000 m (inclusive max) | `GET /spatial/nearby?lat=35.7&lng=51.4&radius=50000` | 200 | 200 | ✅ |
| COORD-24 | radius tiny but > 0 | `GET /spatial/nearby?lat=35.7&lng=51.4&radius=0.0001` | 200 | 200 | ✅ |
| COORD-25 | valid global point outside Tehran (Paris) | `GET /spatial/nearby?lat=48.85&lng=2.35&radius=500` | 422 OUT_OF_STUDY_AREA | 200 | ❌ ISS-13 |
| COORD-26 | lat/lng swapped (lat=51.4, lng=35.7) | `GET /spatial/nearby?lat=51.4&lng=35.7&radius=500` | 422 OUT_OF_STUDY_AREA | 200 | ❌ ISS-13 |
| COORD-27 | exponent notation lat=1e1 (spec: reject) | `GET /spatial/nearby?lat=1e1&lng=51.4&radius=500` | 422 VALIDATION_ERROR | 200 | ❌ ISS-14 |
| COORD-28 | lat=.5 without leading zero (spec: reject) | `GET /spatial/nearby?lat=.5&lng=51.4&radius=500` | 422 VALIDATION_ERROR | 200 | ❌ ISS-14 |
| NEAREST-01 | nearest: k=1 (default) | `GET /spatial/nearest?lat=35.7&lng=51.4` | 200 | 200 | ✅ |
| NEAREST-02 | nearest: k=50 (max) | `GET /spatial/nearest?lat=35.7&lng=51.4&k=50` | 200 | 200 | ✅ |
| NEAREST-03 | nearest: k=0 | `GET /spatial/nearest?lat=35.7&lng=51.4&k=0` | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| NEAREST-04 | nearest: k=51 | `GET /spatial/nearest?lat=35.7&lng=51.4&k=51` | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| NEAREST-05 | nearest: k=2.5 | `GET /spatial/nearest?lat=35.7&lng=51.4&k=2.5` | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| NEAREST-06 | nearest: lng missing | `GET /spatial/nearest?lat=35.7` | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| NEAREST-07 | nearest: unknown layer_id | `GET /spatial/nearest?lat=35.7&lng=51.4&layer_id=zz` | 404 NOT_FOUND | 404 NOT_FOUND | ✅ |
| DIST-01 | distance: two valid points | `GET /spatial/distance?from_lat=35.7&from_lng=51.4&to_lat=35.71&to_lng=51.41` | 200 | 200 | ✅ |
| DIST-02 | distance: to_lng missing | `GET /spatial/distance?from_lat=35.7&from_lng=51.4&to_lat=35.71` | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| DIST-03 | distance: from_lat=100 | `GET /spatial/distance?from_lat=100&from_lng=51.4&to_lat=35.71&to_lng=51.41` | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |

## ۳. نتایج بررسی bbox
| ID | شرح | درخواست | انتظار | واقعی | نتیجه |
|---|---|---|---|---|---|
| BBOX-01 | valid Tehran bbox | `GET /layers/l_01/features?bbox=51.3,35.6,51.5,35.8` | 200 | 200 | ✅ |
| BBOX-02 | valid whole-world bbox | `GET /layers/l_01/features?bbox=-180,-90,180,90` | 200 | 200 | ✅ |
| BBOX-03 | only 3 values | `GET /layers/l_01/features?bbox=51.3,35.6,51.4` | 400 INVALID_BBOX | 400 INVALID_BBOX | ✅ |
| BBOX-04 | 5 values | `GET /layers/l_01/features?bbox=51.3,35.6,51.5,35.8,1` | 400 INVALID_BBOX | 400 INVALID_BBOX | ✅ |
| BBOX-05 | non-numeric values | `GET /layers/l_01/features?bbox=a,b,c,d` | 400 INVALID_BBOX | 400 INVALID_BBOX | ✅ |
| BBOX-06 | minLng > maxLng | `GET /layers/l_01/features?bbox=51.5,35.6,51.3,35.8` | 400 INVALID_BBOX | 400 INVALID_BBOX | ✅ |
| BBOX-07 | minLat > maxLat | `GET /layers/l_01/features?bbox=51.3,35.8,51.5,35.6` | 400 INVALID_BBOX | 400 INVALID_BBOX | ✅ |
| BBOX-08 | empty bbox | `GET /layers/l_01/features?bbox=` | 400 INVALID_BBOX | 400 INVALID_BBOX | ✅ |
| BBOX-09 | lng outside +-180 | `GET /layers/l_01/features?bbox=200,35,201,36` | 400 INVALID_BBOX | 400 INVALID_BBOX | ✅ |
| BBOX-10 | lat outside +-90 | `GET /layers/l_01/features?bbox=51,95,52,96` | 400 INVALID_BBOX | 400 INVALID_BBOX | ✅ |
| BBOX-11 | NaN value | `GET /layers/l_01/features?bbox=NaN,35.6,51.5,35.8` | 400 INVALID_BBOX | 400 INVALID_BBOX | ✅ |
| BBOX-12 | Infinity value | `GET /layers/l_01/features?bbox=51.3,35.6,Infinity,35.8` | 400 INVALID_BBOX | 400 INVALID_BBOX | ✅ |
| BBOX-13 | only commas | `GET /layers/l_01/features?bbox=,,,` | 400 INVALID_BBOX | 400 INVALID_BBOX | ✅ |

## ۴. نتایج بررسی تاریخ

> ⚠️ ردیف‌های «معتبر» (DATE-01..04) فقط به این دلیل ✅ هستند که Backend پارامتر تاریخ را اصلاً نمی‌خواند؛ این ردیف‌ها **اثبات صحت فیلتر تاریخ نیستند** و پس از پیاده‌سازی باید با داده دارای تاریخ دوباره بررسی شوند.

| ID | شرح | درخواست | انتظار | واقعی | نتیجه |
|---|---|---|---|---|---|
| DATE-01 | valid date | `GET /layers/l_01/features?date=2025-03-21` | 200 | 200 | ✅ |
| DATE-02 | valid leap day 2024-02-29 | `GET /layers/l_01/features?date=2024-02-29` | 200 | 200 | ✅ |
| DATE-03 | earliest allowed date 2015-06-23 | `GET /layers/l_01/features?date=2015-06-23` | 200 | 200 | ✅ |
| DATE-04 | valid range start_date/end_date | `GET /layers/l_01/features?start_date=2025-01-01&end_date=2025-06-01` | 200 | 200 | ✅ |
| DATE-05 | slash separator 2025/03/21 | `GET /layers/l_01/features?date=2025/03/21` | 422 VALIDATION_ERROR | 200 | ❌ ISS-10 |
| DATE-06 | day-month-year 21-03-2025 | `GET /layers/l_01/features?date=21-03-2025` | 422 VALIDATION_ERROR | 200 | ❌ ISS-10 |
| DATE-07 | no zero padding 2025-3-21 | `GET /layers/l_01/features?date=2025-3-21` | 422 VALIDATION_ERROR | 200 | ❌ ISS-10 |
| DATE-08 | compact 20250321 | `GET /layers/l_01/features?date=20250321` | 422 VALIDATION_ERROR | 200 | ❌ ISS-10 |
| DATE-09 | datetime instead of date | `GET /layers/l_01/features?date=2025-03-21T10:00:00Z` | 422 VALIDATION_ERROR | 200 | ❌ ISS-10 |
| DATE-10 | non-existent day 2025-02-30 | `GET /layers/l_01/features?date=2025-02-30` | 422 VALIDATION_ERROR | 200 | ❌ ISS-10 |
| DATE-11 | 2023-02-29 (not a leap year) | `GET /layers/l_01/features?date=2023-02-29` | 422 VALIDATION_ERROR | 200 | ❌ ISS-10 |
| DATE-12 | month 13 | `GET /layers/l_01/features?date=2025-13-01` | 422 VALIDATION_ERROR | 200 | ❌ ISS-10 |
| DATE-13 | before 2015-06-23 | `GET /layers/l_01/features?date=2010-01-01` | 422 VALIDATION_ERROR | 200 | ❌ ISS-10 |
| DATE-14 | future date | `GET /layers/l_01/features?date=2030-01-01` | 422 VALIDATION_ERROR | 200 | ❌ ISS-10 |
| DATE-15 | Persian (Jalali) date 1405-08-20 | `GET /layers/l_01/features?date=1405-08-20` | 422 VALIDATION_ERROR | 200 | ❌ ISS-10 |
| DATE-16 | empty date | `GET /layers/l_01/features?date=` | 422 VALIDATION_ERROR | 200 | ❌ ISS-10 |
| DATE-17 | garbage date | `GET /layers/l_01/features?date=abc` | 422 VALIDATION_ERROR | 200 | ❌ ISS-10 |
| DATE-18 | date together with start_date | `GET /layers/l_01/features?date=2025-03-21&start_date=2025-01-01` | 400 INVALID_PARAMETER_COMBINATION | 200 | ❌ ISS-10 |
| DATE-19 | start_date after end_date | `GET /layers/l_01/features?start_date=2025-06-01&end_date=2025-01-01` | 400 INVALID_PARAMETER_COMBINATION | 200 | ❌ ISS-10 |
| DATE-20 | range longer than 366 days | `GET /layers/l_01/features?start_date=2023-01-01&end_date=2025-01-01` | 400 INVALID_PARAMETER_COMBINATION | 200 | ❌ ISS-10 |

## ۵. جمع‌بندی

- **مختصات:** 38 مورد، 34 مطابق. حدود جهانی (شامل مرزها)، نوع داده، مقدار خالی، NaN/Infinity، ویرگول اعشاری و ارقام فارسی همگی با 422 رد می‌شوند. مغایرت‌ها: نبود بررسی محدوده تهران (ISS-13) و پذیرش `1e1` و `.5` (ISS-14).
- **bbox:** 13 مورد، 13 مطابق. قالب و بازه به‌درستی با 400 `INVALID_BBOX` رد می‌شوند؛ اما فیلتر در عمل اعمال نمی‌شود (ISS-01) — جزئیات در `Filters_Pagination_Report.md`.
- **تاریخ:** پارامتر `date`/`start_date`/`end_date` اصلاً پردازش نمی‌شود (ISS-10). از 16 ورودی نامعتبر، **16 مورد با 200 و بدون هیچ خطایی پذیرفته می‌شود**؛ یعنی یک client با تاریخ اشتباه، داده فیلترنشده دریافت می‌کند و متوجه خطا نمی‌شود.
- **تناقض مستندات:** Contract برای bbox نامعتبر 400 می‌گیرد، Validation Spec (§۰-۳) 422؛ تست‌ها از Contract پیروی می‌کنند چون Backend بر مبنای آن ساخته شده است (ISS-12).
