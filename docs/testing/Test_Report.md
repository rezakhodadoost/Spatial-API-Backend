# گزارش نتایج تست — Spatial API Backend

**مسئول:** علی افشار (تست و اعتبارسنجی) · **مرحله:** Task 5، گام ۴ (تست و اعتبارسنجی)  
**تاریخ اجرا:** 2026-12-20 08:29 UTC · **Commit مبنا:** `a96070c`

## ۱. دامنه و مبنا

- **تحت تست:** `backend/main.py` (FastAPI، ۱۶ endpoint، داده Mock و بدون PostGIS).
- **مرجع انتظار رفتار:** `docs/api/API_Contract_Revised.md`؛ برای مواردی که Contract ساکت است (date، class، محدوده تهران، پارامتر ناشناخته/تکراری، `/predict`) `docs/api/Validation_Specification_Revised.md` که خودش «موقت» است. هر مغایرت بین این دو سند در ISS-12 ثبت شده است.
- **خارج از دامنه (فعلاً قابل تست نیست):** اتصال DB واقعی و پاسخ 503، upload، احراز هویت، rate-limit، عملکرد روی داده حجیم.

## ۲. نحوه اجرا

```bash
pip install -r requirements-dev.txt
python -m pytest            # اجرای تست‌ها
python tests/tools/generate_reports.py   # بازتولید گزارش‌ها و نمونه‌ها
```

## ۳. خلاصه نتایج

**269 تست** · ✅ passed: **185** · ❌ مغایرت شناخته‌شده (xfail): **81** · ⏭ skipped: **3** · 🔴 failed: **0** · ⚠️ xpassed: **0**

خروجی `pytest` سبز است چون هر رفتار نادرست به‌صورت *strict xfail* به یک ISS-xx وصل شده؛ به‌محض رفع مشکل، تست XPASS شده و suite قرمز می‌شود تا علامت حذف شود.

| فایل تست | passed | xfail (مغایرت) | skipped |
|---|---|---|---|
| `test_cases.py` | 109 | 37 | 0 |
| `test_error_format.py` | 30 | 3 | 1 |
| `test_feature_collection.py` | 28 | 4 | 0 |
| `test_filters_pagination.py` | 18 | 4 | 2 |
| `test_prediction_endpoint.py` | 0 | 33 | 0 |

## ۴. پوشش به تفکیک endpoint (ماتریس `tests/cases.py`)

| Endpoint | موارد | مطابق | مغایرت شناخته‌شده |
|---|---|---|---|
| `DELETE /health` | 1 | 0 | 1 |
| `GET /health` | 1 | 1 | 0 |
| `GET /layers` | 5 | 5 | 0 |
| `GET /layers/{layer_id}` | 1 | 1 | 0 |
| `GET /layers/{layer_id}/features` | 59 | 37 | 22 |
| `GET /layers/{layer_id}/features/{feature_id}` | 1 | 1 | 0 |
| `GET /nope` | 1 | 1 | 0 |
| `GET /spatial/distance` | 3 | 3 | 0 |
| `GET /spatial/nearby` | 30 | 26 | 4 |
| `GET /spatial/nearest` | 7 | 7 | 0 |
| `POST /layers` | 7 | 6 | 1 |
| `POST /layers/{layer_id}/features` | 7 | 4 | 3 |
| `POST /spatial/buffer` | 6 | 6 | 0 |
| `POST /spatial/intersects` | 3 | 2 | 1 |
| `POST /spatial/within` | 11 | 6 | 5 |
| `PUT /layers/{layer_id}/features/{feature_id}` | 3 | 3 | 0 |

ساختار GeoJSON (FeatureCollection / Feature / Geometry / Properties، ترتیب lon-lat، نبود عضو `crs`) روی ۵ endpoint مکانی در `test_feature_collection.py` بررسی شده و همگی قبول‌اند.

## ۵. مغایرت‌های شناخته‌شده (تعداد تست xfail به‌ازای هر مشکل)

| شناسه | عنوان | تعداد تست |
|---|---|---|
| ISS-01 | فیلتر bbox اعمال نمی‌شود | 2 |
| ISS-02 | JSON خراب ← 422 به‌جای 400 BAD_REQUEST | 3 |
| ISS-03 | پاسخ 405 در قالب استاندارد خطا نیست | 2 |
| ISS-04 | Content-Type نامعتبر ← 422 به‌جای 415 | 1 |
| ISS-05 | Geometry/مختصات بدنه بررسی نمی‌شود | 4 |
| ISS-06 | within نوع Point را می‌پذیرد | 1 |
| ISS-07 | Polygon باز/نامعتبر پذیرفته می‌شود | 1 |
| ISS-08 | پارامتر ناشناخته/تکراری رد نمی‌شود | 2 |
| ISS-10 | فیلترهای date و class پیاده‌سازی نشده‌اند | 21 |
| ISS-11 | endpoint های /predict و /models وجود ندارند | 33 |
| ISS-13 | بررسی محدوده مطالعه (تهران) انجام نمی‌شود | 2 |
| ISS-14 | پارسِ سهل‌گیرانه اعداد (1e1، .5، 10.0) | 3 |
| ISS-15 | nearby/nearest بدون distance_m و meta ناقص | 3 |
| ISS-16 | کلید meta: null در پاسخ‌های غیرلیستی | 1 |
| ISS-19 | محدودیت حجم properties (413) اعمال نمی‌شود | 1 |
| ISS-20 | نبود X-Request-ID / request_id در پاسخ‌ها | 1 |

شرح کامل، شرایط بازتولید، نتیجه مورد انتظار، مسئول و وضعیت در `Issues_Log.md`.

## ۶. تست‌های skip‌شده

| تست | دلیل |
|---|---|
| `test_health_returns_503_when_database_down` | Skipped: health is hard-coded 'connected' in the mock; the 503 SERVICE_UNAVAILABLE path (contract 3.1) needs a real DB dependency to simulate a failure |
| `test_pages_do_not_overlap_and_cover_total` | Skipped: mock backend has only 1 feature(s); needs >= 3 seeded features to walk pages |
| `test_nearby_sorted_by_distance` | Skipped: needs >= 2 features within radius |

## ۷. خروجی خام pytest

```
........................xxxx..........................................xx [ 26%]
x...........xxxxxxxxxxxxxxxxxxx.....xxx.xx..x............x.x..x.x....... [ 53%]
x..........................xx...sx..............................xxxx.x.. [ 80%]
.........x..xx....ssxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx                    [100%]
185 passed, 3 skipped, 81 xfailed in 1.08s
```

## ۸. فایل‌های مرتبط

- `Valid_Invalid_Inputs.md` — فهرست ورودی‌های معتبر/نامعتبر
- `Coordinate_Date_Bounds_Report.md` — گزارش bounds مختصات و تاریخ
- `Filters_Pagination_Report.md` — گزارش فیلترها و صفحه‌بندی
- `Issues_Log.md` — فهرست مشکلات
- `samples/success_responses.json`, `samples/error_responses.json` — نمونه پاسخ‌ها
- `evidence/*.png` — تصاویر شواهد تست
