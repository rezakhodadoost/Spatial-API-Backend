# مستند OpenAPI — Spatial API

**تسک ۱۳ · مسئول: علی افشار** · مرجع تعاملی همراه خود برنامه ارائه می‌شود؛ این فایل راهنمای استفاده و نگهداری آن است.

## ۱. کجا بخوانیم

| ابزار | آدرس (با اجرای `uvicorn backend.main:app`) | کاربرد |
|---|---|---|
| Swagger UI | `http://localhost:8000/docs` | امتحان مستقیم endpointها (Try it out) |
| ReDoc | `http://localhost:8000/redoc` | مطالعه و جست‌وجو؛ نمایش بهتر متن فارسی |
| OpenAPI JSON | `http://localhost:8000/openapi.json` | برای تولید client یا import در Postman/Insomnia |
| نسخه ثابت در ریپو | `docs/api/openapi.json` | مرجع بدون نیاز به اجرای سرور |

> نکته: Swagger UI و ReDoc فایل‌های JS خود را از CDN (`cdn.jsdelivr.net`) می‌گیرند؛ بدون اینترنت صفحه خالی می‌ماند. `openapi.json` در هر حال کار می‌کند.

## ۲. فهرست endpointها

| متد | مسیر | خلاصه | موفق | خطاها |
|---|---|---|---|---|
| `GET` | `/health` | Service health check | `200` | — |
| `GET` | `/layers` | List layers | `200` | `422` |
| `POST` | `/layers` | Create layer | `201` | `422` |
| `GET` | `/layers/{layer_id}` | Get layer | `200` | `404` |
| `DELETE` | `/layers/{layer_id}` | Delete layer | `200` | `404` |
| `GET` | `/layers/{layer_id}/features` | List features of a layer | `200` | `400` `404` `422` |
| `POST` | `/layers/{layer_id}/features` | Create feature | `201` | `404` `422` |
| `GET` | `/layers/{layer_id}/features/{feature_id}` | Get feature | `200` | `404` |
| `PUT` | `/layers/{layer_id}/features/{feature_id}` | Update feature | `200` | `404` `422` |
| `DELETE` | `/layers/{layer_id}/features/{feature_id}` | Delete feature | `200` | `404` |
| `GET` | `/spatial/nearby` | Search features near a point | `200` | `404` `422` |
| `GET` | `/spatial/nearest` | Find the nearest features to a point | `200` | `404` `422` |
| `POST` | `/spatial/within` | Features within a polygon | `200` | `404` `422` |
| `POST` | `/spatial/intersects` | Features intersecting a geometry | `200` | `404` `422` |
| `GET` | `/spatial/distance` | Distance between two points | `200` | `422` |
| `POST` | `/spatial/buffer` | Create a buffer around a geometry | `200` | `422` |

شرح کامل هر endpoint (پارامترها، محدودیت‌ها، نمونه درخواست/پاسخ، خطاها) در Swagger/ReDoc است. قراردادهای عمومی (قالب موفق/خطا، صفحه‌بندی، مختصات، سقف‌ها) در توضیح اول همان صفحه آمده است.

## ۳. اصل «مستندات = رفتار واقعی کد»

طبق شرح تسک، قرارداد نباید مستقل از رفتار کد تغییر کند. بنابراین:

* هرچه مستند شده **همین امروز** رخ می‌دهد؛ هر نمونه پاسخ با اجرای واقعی درخواست روی برنامه تست می‌شود.
* رفتاری که `API_Contract_Revised.md` می‌خواهد ولی کد هنوز ندارد، به‌صورت «محدودیت‌های فعلی» در توضیح همان endpoint (با شناسه `ISS-xx` از `docs/testing/Issues_Log.md`) آمده، نه به‌عنوان قابلیت فعال.
* نمونه‌های واقعی از کد: `docs/testing/samples/*.json`.

### محدودیت‌های فعلی که در مستند علامت‌گذاری شده‌اند

| ISS | رفتار فعلی | رفتار قرارداد |
|---|---|---|
| ISS-01 | `bbox` فقط اعتبارسنجی می‌شود، فیلتر نمی‌کند | فیلتر مکانی |
| ISS-02 / 04 | JSON خراب و Content-Type نادرست ← `422` | `400 BAD_REQUEST` / `415` |
| ISS-03 | `405` با بدنه `{"detail": …}` | قالب استاندارد خطا |
| ISS-05/06/07 | مختصات، نوع و بسته‌بودن Geometry بدنه بررسی نمی‌شود | `400 INVALID_GEOMETRY` / `422` |
| ISS-08 | پارامتر ناشناخته/تکراری نادیده گرفته می‌شود | (پیشنهاد Validation Spec) |
| ISS-10 | `date`، `start_date`، `end_date`، `class` نادیده گرفته می‌شوند | (Validation Spec) |
| ISS-13 | محدوده تهران بررسی نمی‌شود | (Validation Spec، موقت) |
| ISS-15 | نبود `distance_m`، `meta` ناقص در `nearest` | بخش‌های ۳.۱۱ و ۳.۱۲ قرارداد |
| ISS-19 | سقف 10KB برای `properties` اعمال نمی‌شود | `413` |
| ISS-20 | هدر `X-Request-ID` وجود ندارد | (Validation Spec §10) |

وقتی هر کدام رفع شد: متن آن endpoint را در `backend/openapi_docs.py` اصلاح کنید؛ تست
`test_documented_not_enforced_limitations_are_still_true` همان لحظه قرمز می‌شود و یادآوری می‌کند.

## ۴. چطور مستندات را نگه داریم

ساختار: همه متن‌ها و نمونه‌ها در **`backend/openapi_docs.py`** هستند و روی schema تولیدشده اعمال می‌شوند. تنها تغییر در `backend/main.py` یک بلوک ۸ خطی انتهای فایل است. به همین دلیل مسعود و پرنیان هنگام تغییر مسیرها/مدل‌ها با این تسک تعارض Merge پیدا نمی‌کنند.

**افزودن endpoint یا پارامتر جدید:**

1. در `main.py` endpoint را بنویسید.
2. در `openapi_docs.py` یک `Op(...)` با کلید `("get", "/api/v1/...")` اضافه کنید (summary، description، نمونه‌ها با `Req` اجراکننده)، پارامتر جدید را در `PARAM_DOCS` و مدل جدید را در `SCHEMA_DOCS` بیاورید.
3. `python scripts/export_openapi.py` را اجرا و `docs/api/openapi.json` را commit کنید.
4. `python -m pytest tests/test_openapi_docs.py`.

اگر مرحله ۲ فراموش شود Swagger همچنان کار می‌کند (توضیح خودکار FastAPI)، اما تست‌ها قرمز می‌شوند و endpoint بی‌مستند را نام می‌برند.

**تست‌ها (`tests/test_openapi_docs.py`) این‌ها را کنترل می‌کنند:**
هر endpoint summary/description/tag دارد · هر پارامتر توضیح و نمونه دارد · هر پاسخ نمونه دارد · همه خطاها `ErrorResponse` هستند (نه `HTTPValidationError` پیش‌فرض FastAPI) · همه `$ref`ها درست‌اند و سند OpenAPI معتبر است · هر نمونه روی برنامه واقعی اجرا می‌شود (کد HTTP، `error.code` و ساختار بدنه) · سقف‌های نوشته‌شده با bound واقعی مدل‌ها یکی است · `openapi.json` ثابت با کد هم‌خوان است.

## ۵. هماهنگی‌ها (طبق شرح تسک)

| با | موضوع | وضعیت |
|---|---|---|
| مبینا (Logging) | `X-Request-ID`، فیلد `request_id` و Metadata در پاسخ‌ها | **هنوز وجود ندارد.** در توضیح کلی API به‌عنوان «پیاده‌سازی نشده» آمده؛ پس از پیاده‌سازی، هدر و مثال پاسخ را به `openapi_docs.py` اضافه کنید. نیاز به تصمیم: همان ISS-12 (قالب خطای قرارداد در برابر Validation Spec). |
| ماهان (PostGIS) | سقف‌های `limit`/`radius`/`k`، خروجی حجیم، Simplification، Cache | سقف‌های فعلی در جدول «صفحه‌بندی» ثبت شده‌اند. Simplification و Cache **وجود ندارند** و در مستند هم نیامده‌اند. هر پارامتر/هدر یا تغییر سقف جدید باید به علی اعلام شود. |
| پرنیان (Merge) | فایل‌های مشترک | `backend/main.py` (۸ خط انتهایی)، `docs/api/openapi.json` (پس از هر Merge که مسیر/مدل/سقفی را عوض کرده، دوباره Export شود). |

## ۶. محدودیت‌های شناخته‌شده خود مستندات

* **جهت متن در Swagger UI:** Swagger متن را چپ‌به‌راست می‌چیند؛ در جمله‌های فارسی که کلمه انگلیسی/کد دارند ترتیب کلمات و جای نقطه ممکن است کمی جابه‌جا دیده شود. محتوا درست است؛ ReDoc بهتر نمایش می‌دهد. برطرف‌کردن کامل نیازمند صفحه `/docs` سفارشی با CSS راست‌به‌چپ است (تغییر خارج از دامنه این تسک؛ در صورت نیاز جداگانه انجام می‌شود).
* **عنوان API:** هنوز «Spatial API (Stub)» است (در `main.py`)، چون تغییر آن رفتار برنامه را عوض نمی‌کند ولی مالک آن مسعود است.
* **۵۰۰:** پاسخ خطای پیش‌بینی‌نشده JSON نیست و به‌صورت عمومی در توضیح API ذکر شده، نه در هر endpoint.
