"""OpenAPI documentation layer for the Spatial API (Task 13 - Ali Afshar).

Why a separate module?
  * ``backend/main.py`` is shared by several people. Keeping all prose, examples and
    schema fixes here means the only change in main.py is two lines at the end of the file
    and nobody has to resolve merge conflicts around route decorators.
  * It changes *documentation only*. No route, model or validation behaviour is touched.

Rule followed: the documentation describes what the code does TODAY. Behaviour that the
API Contract (docs/api/API_Contract_Revised.md) asks for but the code does not do yet is
listed in the endpoint's "محدودیت‌های فعلی" section instead of being presented as working.
See docs/testing/Issues_Log.md (ISS-xx) for the defect list.

Every example in this file carries the request that produces it (``trigger``). The request
is NOT written to the OpenAPI document; tests/test_openapi_docs.py replays every trigger
against the real application and fails if status code, error code or response shape drift,
so the examples cannot silently rot.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional

P = "/api/v1"
L = f"{P}/layers/{{layer_id}}"
LF = f"{L}/features"
LFF = f"{LF}/{{feature_id}}"


# =============================================================================== info
API_DESCRIPTION = """
Spatial API ارائه‌دهنده عملیات روی **لایه‌ها (Layers)** و **عارضه‌های مکانی (Features)** با قالب GeoJSON است.

> ⚠️ **نسخه فعلی Stub است.** پایگاه‌داده وصل نیست؛ فقط یک لایه (`l_01`) و یک Feature (`f_1001`) وجود دارد
> و عملیات ایجاد/ویرایش/حذف چیزی ذخیره نمی‌کنند. فقط **ساختار** درخواست و پاسخ و قواعد اعتبارسنجی معتبر است؛
> مقادیر (مثل `distance_m` یا مساحت buffer) ثابت و ساختگی‌اند.

## قراردادهای عمومی

| مورد | مقدار |
|---|---|
| Base path | `/api/v1` |
| قالب داده | JSON (`application/json`)؛ داده مکانی طبق GeoJSON (RFC 7946) |
| سیستم مختصات | WGS84 (`EPSG:4326`)؛ ترتیب مختصات **`[longitude, latitude]`** (اول طول، بعد عرض) |
| واحد فاصله | متر |
| احراز هویت | ندارد (در این فاز) |

## قالب پاسخ موفق

```json
{ "success": true, "data": { }, "meta": { "count": 1, "total": 1, "limit": 100, "offset": 0 } }
```
`meta` فقط در پاسخ‌های لیستی/جستجوی مکانی مقدار دارد. در سایر پاسخ‌ها فعلاً کلید `meta` با مقدار `null` برمی‌گردد.
* `meta.count` تعداد آیتم‌های همین صفحه، `meta.total` تعداد کل نتایج منطبق قبل از صفحه‌بندی است.

## قالب پاسخ خطا

```json
{ "success": false,
  "error": { "code": "VALIDATION_ERROR", "message": "…", "details": [ { "field": "lat", "issue": "…" } ] } }
```
* `details` همیشه آرایه است؛ در خطای 422 **همه** خطاهای فیلدی با هم گزارش می‌شوند.
* `details[].field` نام پارامتر/فیلد است (فیلد تو در تو با نقطه، مثل `geometry.type`).
* `error.message` و `details[].issue` پیام‌های قابل‌خواندن‌اند و ممکن است تغییر کنند؛ **برای منطق برنامه از `error.code` و کد HTTP استفاده کنید.**

| HTTP | `error.code` | مفهوم |
|---|---|---|
| 400 | `INVALID_BBOX` | قالب یا مقدار `bbox` نامعتبر |
| 404 | `NOT_FOUND` | لایه، Feature یا مسیر وجود ندارد |
| 422 | `VALIDATION_ERROR` | نوع، قالب یا محدوده پارامتر/فیلد نامعتبر یا ناقص |

### پاسخ‌هایی که در قالب بالا **نیستند** (رفتار فعلی)
* `405 Method Not Allowed` از خود framework می‌آید: `{"detail": "Method Not Allowed"}` + هدر `Allow`.
* خطای پیش‌بینی‌نشده `500` متن ساده `Internal Server Error` است، نه JSON.
* JSON خراب (syntax نامعتبر) و `Content-Type` نادرست در حال حاضر `422 VALIDATION_ERROR` می‌دهند
  (قرارداد: `400 BAD_REQUEST` و `415`).

## صفحه‌بندی
پارامترهای `limit` و `offset` (query، یا در بدنه برای `within`/`intersects`). مقدار پیش‌فرض و سقف `limit` به endpoint بستگی دارد:

| Endpoint | پیش‌فرض | حداکثر |
|---|---|---|
| `GET /layers` | 20 | 100 |
| `GET /layers/{layer_id}/features` | 100 | 1000 |
| `GET /spatial/nearby` | 50 | 500 |
| `POST /spatial/within`، `POST /spatial/intersects` | 100 | 1000 |
| `GET /spatial/nearest` | `k` = 1 | `k` ≤ 50 |

`offset` بزرگ‌تر از `total` خطا نیست؛ صفحه خالی با `meta.total` درست برمی‌گردد.

## هدرها، Request ID، Simplification و Cache
* **`X-Request-ID`**: هنوز پیاده‌سازی نشده (در حال هماهنگی با مسئول Logging). پاسخ‌ها فعلاً این هدر را ندارند.
* **Geometry Simplification** و **Cache**: هنوز وجود ندارند؛ پاسخ‌ها همیشه Geometry کامل و بدون cache هستند.
  پس از تکمیل بهینه‌سازی PostGIS، پارامتر/هدر مربوط در همین مستند اضافه می‌شود.
* **سقف خروجی**: جدول بالا؛ اندازه `properties` (10KB) و تعداد رأس‌های Polygon (1000) در قرارداد آمده ولی هنوز اعمال نمی‌شود.
"""

TAGS = [
    {"name": "Health", "description": "بررسی سلامت سرویس."},
    {"name": "Layers", "description": "مدیریت لایه‌ها: فهرست، جزئیات، ایجاد و حذف."},
    {"name": "Features", "description": "عارضه‌های مکانی (GeoJSON Feature) داخل یک لایه: فهرست با فیلتر، جزئیات، ایجاد، ویرایش و حذف."},
    {"name": "Spatial", "description": "پرس‌وجوهای مکانی: nearby، nearest، within، intersects، distance و buffer."},
]


# =============================================================================== data model
@dataclass(frozen=True)
class Req:
    """A concrete request used to trigger (and verify) an example."""
    method: str
    url: str
    json: Any = None
    raw: Optional[str] = None
    ctype: Optional[str] = None


@dataclass(frozen=True)
class Ex:
    status: int
    name: str
    summary: str
    value: dict
    trigger: Req


@dataclass
class Op:
    summary: str
    description: str
    ok: int  # success status
    ok_description: str
    examples: list[Ex]
    error_descriptions: dict[int, str] = field(default_factory=dict)
    request_examples: dict[str, dict] = field(default_factory=dict)  # name -> {"summary", "value"}


# =============================================================================== sample payloads
LAYER = {"id": "l_01", "name": "Hospitals", "description": "نمونه", "geometry_type": "Point", "srid": 4326,
         "feature_count": 1, "created_at": "2025-01-01T10:00:00Z", "bbox": None}
LAYER_DETAIL = {**LAYER, "bbox": [51.3, 35.6, 51.5, 35.8]}
FEATURE = {"type": "Feature", "id": "f_1001",
           "geometry": {"type": "Point", "coordinates": [51.389, 35.6892]},
           "properties": {"layer_id": "l_01", "name": "نمونه", "category": "hospital",
                          "created_at": "2025-01-01T10:00:00Z", "updated_at": "2025-01-01T10:00:00Z"}}
FC = {"type": "FeatureCollection", "features": [FEATURE]}
POLYGON = {"type": "Polygon", "coordinates": [[[51.3, 35.6], [51.5, 35.6], [51.5, 35.8], [51.3, 35.8], [51.3, 35.6]]]}
POINT = {"type": "Point", "coordinates": [51.389, 35.6892]}


def success(data, meta=None) -> dict:
    return {"success": True, "data": data, "meta": meta}


def error(code: str, message: str, details: Optional[list] = None) -> dict:
    return {"success": False, "error": {"code": code, "message": message, "details": details or []}}


def page_meta(count=1, total=1, limit=100, offset=0) -> dict:
    return {"count": count, "total": total, "limit": limit, "offset": offset}


MSG_VALIDATION = "پارامترهای درخواست نامعتبر هستند."
MSG_LAYER_404 = "لایه یافت نشد."
MSG_FEATURE_404 = "Feature یا Layer یافت نشد."


def ex422(name, summary, trigger, field_, issue) -> Ex:
    return Ex(422, name, summary, error("VALIDATION_ERROR", MSG_VALIDATION, [{"field": field_, "issue": issue}]), trigger)


def ex404_layer(trigger) -> Ex:
    return Ex(404, "layer_not_found", "لایه وجود ندارد", error("NOT_FOUND", MSG_LAYER_404), trigger)


def ex404_feature(trigger) -> Ex:
    return Ex(404, "feature_not_found", "Feature یا Layer وجود ندارد", error("NOT_FOUND", MSG_FEATURE_404), trigger)


NEARBY_Q = "lat=35.6892&lng=51.389&radius=1000"
NO_PARAMS_NOTE = "این endpoint پارامتر ندارد؛ پارامتر ناشناخته بی‌صدا نادیده گرفته می‌شود."

# =============================================================================== operations
OPS: dict[tuple[str, str], Op] = {}

OPS[("get", f"{P}/health")] = Op(
    summary="Service health check",
    description=(
        "بررسی در دسترس بودن سرویس.\n\n"
        "**رفتار فعلی:** مقدار `database` همیشه `connected` است چون هنوز به PostGIS وصل نیست.\n\n"
        "**قرارداد (هنوز غیرقابل‌مشاهده):** با قطع دیتابیس باید `503` و `error.code = SERVICE_UNAVAILABLE` برگردد، "
        "نه `200` با وضعیت ناسالم.\n\n" + NO_PARAMS_NOTE),
    ok=200, ok_description="سرویس در دسترس است.",
    examples=[Ex(200, "healthy", "سرویس سالم",
                 success({"status": "ok", "database": "connected", "version": "1.0.0",
                          "timestamp": "2026-12-20T08:22:01.353403+00:00"}), Req("GET", f"{P}/health"))],
)

OPS[("get", f"{P}/layers")] = Op(
    summary="List layers",
    description=(
        "فهرست لایه‌ها با صفحه‌بندی و فیلتر نوع Geometry.\n\n"
        "* `geometry_type` فقط یکی از `Point`، `LineString`، `Polygon`، `Mixed` (حساس به حروف بزرگ و کوچک).\n"
        "* `bbox` در فهرست لایه‌ها برگردانده نمی‌شود (فقط در جزئیات لایه)."),
    ok=200, ok_description="فهرست لایه‌ها (ممکن است خالی باشد).",
    error_descriptions={422: "`limit`/`offset`/`geometry_type` نامعتبر."},
    examples=[
        Ex(200, "default", "بدون پارامتر", success([{**LAYER}], page_meta(1, 1, 20, 0)), Req("GET", f"{P}/layers")),
        ex422("limit_out_of_range", "limit خارج از بازه 1 تا 100", Req("GET", f"{P}/layers?limit=101"),
              "limit", "Input should be less than or equal to 100"),
    ],
)

OPS[("post", f"{P}/layers")] = Op(
    summary="Create layer",
    description=(
        "ایجاد لایه جدید.\n\n"
        "**محدودیت‌های فعلی (Stub):**\n"
        "* چیزی ذخیره نمی‌شود؛ `id` همیشه `l_mock` است و `feature_count` برابر 0.\n"
        "* یکتا بودن `name` و پاسخ `409 CONFLICT` (قرارداد) هنوز اعمال نمی‌شود.\n"
        "* JSON خراب و `Content-Type` غیر JSON فعلاً `422` می‌دهند، نه `400`/`415` (ISS-02، ISS-04)."),
    ok=201, ok_description="لایه ساخته شد.",
    error_descriptions={422: "فیلد اجباری ناقص، `name` خالی یا بیش از 100 کاراکتر، `geometry_type` نامعتبر، `srid` غیر از 4326 یا JSON خراب."},
    request_examples={
        "point_layer": {"summary": "لایه نقطه‌ای", "value": {"name": "Parks", "description": "پارک‌های تهران", "geometry_type": "Point"}},
    },
    examples=[
        Ex(201, "created", "لایه ساخته‌شده (مقادیر ثابت Stub)",
           success({"id": "l_mock", "name": "Parks", "description": "پارک‌های تهران", "geometry_type": "Point", "srid": 4326,
                    "feature_count": 0, "created_at": "2026-12-20T08:22:01.353403+00:00", "bbox": None}),
           Req("POST", f"{P}/layers", {"name": "Parks", "description": "پارک‌های تهران", "geometry_type": "Point"})),
        ex422("empty_name", "نام خالی", Req("POST", f"{P}/layers", {"name": "", "geometry_type": "Point"}),
              "name", "String should have at least 1 character"),
        ex422("unsupported_srid", "فقط srid=4326 پذیرفته می‌شود", Req("POST", f"{P}/layers", {"name": "a", "geometry_type": "Point", "srid": 3857}),
              "srid", "Input should be 4326"),
    ],
)

OPS[("get", L)] = Op(
    summary="Get layer",
    description="جزئیات یک لایه همراه با `bbox` (`[minLng, minLat, maxLng, maxLat]`).\n\nدر Stub فقط `layer_id = l_01` وجود دارد.",
    ok=200, ok_description="جزئیات لایه.",
    error_descriptions={404: "لایه وجود ندارد."},
    examples=[
        Ex(200, "found", "لایه موجود", success(LAYER_DETAIL), Req("GET", f"{P}/layers/l_01")),
        ex404_layer(Req("GET", f"{P}/layers/zz")),
    ],
)

OPS[("delete", L)] = Op(
    summary="Delete layer",
    description=(
        "حذف لایه همراه با همه Featureهای آن (Cascade). در قرارداد، عملیات باید در یک تراکنش انجام شود و "
        "تعداد Featureهای حذف‌شده در `deleted_features` گزارش شود.\n\n**Stub:** چیزی واقعاً حذف نمی‌شود."),
    ok=200, ok_description="لایه حذف شد.",
    error_descriptions={404: "لایه وجود ندارد."},
    examples=[
        Ex(200, "deleted", "حذف موفق", success({"id": "l_01", "deleted": True, "deleted_features": 1}), Req("DELETE", f"{P}/layers/l_01")),
        ex404_layer(Req("DELETE", f"{P}/layers/zz")),
    ],
)

OPS[("get", LF)] = Op(
    summary="List features of a layer",
    description=(
        "فهرست Featureهای یک لایه به‌صورت GeoJSON `FeatureCollection` با فیلتر و صفحه‌بندی.\n\n"
        "**فیلترها (همه اختیاری و قابل ترکیب با AND):**\n"
        "* `bbox` — قالب `minLng,minLat,maxLng,maxLat` در EPSG:4326؛ دقیقاً ۴ عدد، `min ≤ max`، lng در [-180, 180] و lat در [-90, 90]. "
        "قالب/مقدار نامعتبر → `400 INVALID_BBOX`.\n"
        "* `category` — تطبیق دقیق و **حساس به حروف** با `properties.category`. مقدار ناشناخته خطا نیست؛ نتیجه خالی است.\n\n"
        "**محدودیت‌های فعلی:**\n"
        "* ⚠️ `bbox` فقط **اعتبارسنجی** می‌شود و روی نتیجه اعمال **نمی‌شود** (ISS-01).\n"
        "* پارامترهای `date`، `start_date`، `end_date` و `class` (Validation Spec) پیاده‌سازی نشده‌اند و **بی‌صدا نادیده گرفته می‌شوند**؛ "
        "مقدار نامعتبر هم خطا نمی‌دهد (ISS-10).\n"
        "* پارامتر ناشناخته یا تکراری (`limt=5`، `limit=5&limit=10`) خطا نمی‌دهد (ISS-08)."),
    ok=200, ok_description="`FeatureCollection` همراه با `meta` صفحه‌بندی (ممکن است خالی باشد).",
    error_descriptions={400: "`bbox` نامعتبر.", 404: "لایه وجود ندارد.", 422: "`limit`/`offset` نامعتبر."},
    examples=[
        Ex(200, "default", "بدون فیلتر", success(FC, page_meta(1, 1, 100, 0)), Req("GET", f"{P}/layers/l_01/features")),
        Ex(200, "bbox_and_category", "bbox + category + صفحه‌بندی",
           success(FC, page_meta(1, 1, 10, 0)),
           Req("GET", f"{P}/layers/l_01/features?bbox=51.3,35.6,51.5,35.8&category=hospital&limit=10&offset=0")),
        Ex(200, "empty_page", "offset بعد از انتها (خطا نیست)",
           success({"type": "FeatureCollection", "features": []}, page_meta(0, 1, 100, 500)),
           Req("GET", f"{P}/layers/l_01/features?offset=500")),
        Ex(400, "invalid_bbox", "bbox با ۳ مقدار",
           error("INVALID_BBOX", "فرمت bbox نامعتبر است.", [{"field": "bbox", "issue": "expected minLng,minLat,maxLng,maxLat"}]),
           Req("GET", f"{P}/layers/l_01/features?bbox=51.3,35.6,51.4")),
        ex404_layer(Req("GET", f"{P}/layers/zz/features")),
        ex422("limit_out_of_range", "limit خارج از بازه 1 تا 1000", Req("GET", f"{P}/layers/l_01/features?limit=0"),
              "limit", "Input should be greater than or equal to 1"),
    ],
)

OPS[("post", LF)] = Op(
    summary="Create feature",
    description=(
        "افزودن Feature جدید به لایه. بدنه یک GeoJSON `Feature` است (`type` باید دقیقاً `\"Feature\"` باشد).\n\n"
        "**Geometry:** یکی از `Point`، `LineString`، `Polygon`، `MultiPoint`، `MultiLineString`، `MultiPolygon`.\n\n"
        "**محدودیت‌های فعلی (Stub):**\n"
        "* پاسخ همیشه Feature نمونه `f_1001` است و **بازتاب بدنه ارسالی نیست**.\n"
        "* ساختار و بازه `coordinates` بررسی **نمی‌شود** (مثلاً `[500, 95]` پذیرفته می‌شود) و سازگاری نوع Geometry با نوع لایه چک **نمی‌شود** (ISS-05).\n"
        "* سقف 10KB برای `properties` (`413`) اعمال نمی‌شود (ISS-19)."),
    ok=201, ok_description="Feature ساخته شد.",
    error_descriptions={404: "لایه وجود ندارد.", 422: "`type`/`geometry` ناقص یا نامعتبر (مثلاً نوع Geometry ناشناخته)."},
    request_examples={"point_feature": {"summary": "Feature نقطه‌ای", "value": {
        "type": "Feature", "geometry": POINT, "properties": {"name": "نقطه جدید", "category": "park"}}}},
    examples=[
        Ex(201, "created", "Feature ساخته‌شده (نمونه ثابت Stub)", success(FEATURE),
           Req("POST", f"{P}/layers/l_01/features", {"type": "Feature", "geometry": POINT, "properties": {"name": "نقطه جدید", "category": "park"}})),
        ex404_layer(Req("POST", f"{P}/layers/zz/features", {"type": "Feature", "geometry": POINT})),
        ex422("unknown_geometry_type", "نوع Geometry ناشناخته",
              Req("POST", f"{P}/layers/l_01/features", {"type": "Feature", "geometry": {"type": "Circle", "coordinates": [51, 35]}}),
              "geometry.type", "Input should be 'Point', 'LineString', 'Polygon', 'MultiPoint', 'MultiLineString' or 'MultiPolygon'"),
    ],
)

OPS[("get", LFF)] = Op(
    summary="Get feature",
    description="دریافت یک Feature. در مسیرهای شامل `layer_id` و `feature_id`، Feature باید متعلق به همان لایه باشد؛ در غیر این صورت `404`.\n\nدر Stub فقط `f_1001` در `l_01` وجود دارد.",
    ok=200, ok_description="یک GeoJSON `Feature`.",
    error_descriptions={404: "لایه یا Feature وجود ندارد (یا Feature متعلق به آن لایه نیست)."},
    examples=[
        Ex(200, "found", "Feature موجود", success(FEATURE), Req("GET", f"{P}/layers/l_01/features/f_1001")),
        ex404_feature(Req("GET", f"{P}/layers/l_01/features/zz")),
    ],
)

OPS[("put", LFF)] = Op(
    summary="Update feature",
    description=(
        "ویرایش Feature. حداقل یکی از `geometry` یا `properties` الزامی است.\n\n"
        "* فقط `geometry` ← `properties` قبلی حفظ می‌شود؛ فقط `properties` ← `geometry` قبلی حفظ می‌شود.\n"
        "* `properties` ارسالی **جایگزین کامل** `properties` قبلی می‌شود (merge نیست).\n"
        "* ارسال `null` برای حذف فیلد پشتیبانی نمی‌شود.\n\n"
        "**Stub:** تغییری ذخیره نمی‌شود و پاسخ همیشه Feature نمونه است. مختصات `geometry` بررسی نمی‌شود (ISS-05)."),
    ok=200, ok_description="Feature به‌روزشده.",
    error_descriptions={404: "لایه یا Feature وجود ندارد.", 422: "هیچ‌کدام از `geometry`/`properties` ارسال نشده یا مقدار نامعتبر است."},
    request_examples={"update_properties": {"summary": "فقط properties", "value": {"properties": {"name": "نام جدید", "category": "hospital"}}}},
    examples=[
        Ex(200, "updated", "ویرایش موفق (نمونه ثابت Stub)", success(FEATURE),
           Req("PUT", f"{P}/layers/l_01/features/f_1001", {"properties": {"name": "نام جدید", "category": "hospital"}})),
        ex404_feature(Req("PUT", f"{P}/layers/l_01/features/zz", {"properties": {"a": 1}})),
        ex422("empty_body", "هیچ فیلدی ارسال نشده", Req("PUT", f"{P}/layers/l_01/features/f_1001", {}),
              "request", "Value error, حداقل یکی از geometry یا properties باید ارسال شود."),
    ],
)

OPS[("delete", LFF)] = Op(
    summary="Delete feature",
    description="حذف یک Feature از لایه. **Stub:** چیزی واقعاً حذف نمی‌شود.",
    ok=200, ok_description="Feature حذف شد.",
    error_descriptions={404: "لایه یا Feature وجود ندارد."},
    examples=[
        Ex(200, "deleted", "حذف موفق", success({"id": "f_1001", "deleted": True, "deleted_features": None}),
           Req("DELETE", f"{P}/layers/l_01/features/f_1001")),
        ex404_feature(Req("DELETE", f"{P}/layers/l_01/features/zz")),
    ],
)

OPS[("get", f"{P}/spatial/nearby")] = Op(
    summary="Search features near a point",
    description=(
        "Featureهای داخل شعاع `radius` متر از نقطه `(lat, lng)`.\n\n"
        "* `lat` در [-90, 90]، `lng` در [-180, 180]، `radius` در (0, 50000] متر. هر سه **اجباری**‌اند. "
        "**دقت کنید `lat` و `lng` جابه‌جا نشوند** (در پارامتر query اول عرض، در GeoJSON اول طول).\n"
        "* `layer_id` و `category` اختیاری‌اند؛ `layer_id` ناموجود → `404`.\n"
        "* مختصات معتبر جهانی ولی خارج از تهران فعلاً پذیرفته می‌شود (ISS-13).\n\n"
        "**محدودیت‌های فعلی (Stub):** `properties.distance_m` و مرتب‌سازی بر اساس فاصله (قرارداد) هنوز وجود ندارد؛ "
        "نتیجه همیشه همان Feature نمونه است و `radius` روی آن اثر ندارد."),
    ok=200, ok_description="`FeatureCollection` همراه با `meta` صفحه‌بندی (ممکن است خالی باشد).",
    error_descriptions={404: "`layer_id` وجود ندارد.", 422: "مقدار ناقص، غیرعددی یا خارج از بازه (همه خطاها با هم گزارش می‌شوند)."},
    examples=[
        Ex(200, "found", "نزدیک بیمارستان نمونه", success(FC, page_meta(1, 1, 50, 0)),
           Req("GET", f"{P}/spatial/nearby?{NEARBY_Q}&category=hospital")),
        ex404_layer(Req("GET", f"{P}/spatial/nearby?{NEARBY_Q}&layer_id=zz")),
        Ex(422, "multiple_errors", "چند خطا هم‌زمان گزارش می‌شود",
           error("VALIDATION_ERROR", MSG_VALIDATION,
                 [{"field": "lat", "issue": "Input should be a valid number, unable to parse string as a number"},
                  {"field": "radius", "issue": "Input should be greater than 0"}]),
           Req("GET", f"{P}/spatial/nearby?lat=abc&lng=51.4&radius=0")),
    ],
)

OPS[("get", f"{P}/spatial/nearest")] = Op(
    summary="Find the nearest features to a point",
    description=(
        "`k` نزدیک‌ترین Feature به نقطه `(lat, lng)`.\n\n"
        "* `lat` و `lng` اجباری؛ `k` بین 1 و 50 (پیش‌فرض 1)؛ `layer_id` اختیاری (ناموجود → `404`).\n\n"
        "**محدودیت‌های فعلی (Stub):** `meta` فقط `count` دارد (`total`/`limit`/`offset` برابر `null`)؛ "
        "`properties.distance_m` و مرتب‌سازی (قرارداد) هنوز وجود ندارد."),
    ok=200, ok_description="`FeatureCollection` (حداکثر `k` آیتم).",
    error_descriptions={404: "`layer_id` وجود ندارد.", 422: "مقدار ناقص یا خارج از بازه."},
    examples=[
        Ex(200, "found", "نزدیک‌ترین Feature", success(FC, {"count": 1, "total": None, "limit": None, "offset": None}),
           Req("GET", f"{P}/spatial/nearest?lat=35.7&lng=51.4&k=1")),
        ex404_layer(Req("GET", f"{P}/spatial/nearest?lat=35.7&lng=51.4&layer_id=zz")),
        ex422("k_out_of_range", "k بیش از 50", Req("GET", f"{P}/spatial/nearest?lat=35.7&lng=51.4&k=51"),
              "k", "Input should be less than or equal to 50"),
    ],
)

OPS[("post", f"{P}/spatial/within")] = Op(
    summary="Features within a polygon",
    description=(
        "Featureهای **کاملاً داخل** یک Polygon/MultiPolygon.\n\n"
        "* بدنه: `geometry` (اجباری)، `layer_id` (اختیاری، ناموجود → `404`)، `limit` (1 تا 1000، پیش‌فرض 100)، `offset` (≥ 0).\n"
        "* قرارداد: فقط Polygon/MultiPolygon، حلقه بسته، حداکثر 1000 رأس.\n\n"
        "**محدودیت‌های فعلی:** نوع Geometry (Point هم پذیرفته می‌شود)، بسته بودن حلقه، بازه مختصات و تعداد رأس‌ها "
        "بررسی **نمی‌شود** (ISS-05، ISS-06، ISS-07)؛ نتیجه همیشه Feature نمونه است."),
    ok=200, ok_description="`FeatureCollection` همراه با `meta` صفحه‌بندی.",
    error_descriptions={404: "`layer_id` وجود ندارد.", 422: "`geometry` ناقص/نامعتبر، `limit`/`offset` خارج از بازه یا JSON خراب."},
    request_examples={"polygon": {"summary": "Polygon روی تهران", "value": {"geometry": POLYGON, "limit": 10}}},
    examples=[
        Ex(200, "found", "Feature داخل Polygon", success(FC, page_meta(1, 1, 10, 0)),
           Req("POST", f"{P}/spatial/within", {"geometry": POLYGON, "limit": 10})),
        ex404_layer(Req("POST", f"{P}/spatial/within", {"geometry": POLYGON, "layer_id": "zz"})),
        ex422("limit_out_of_range", "limit=0", Req("POST", f"{P}/spatial/within", {"geometry": POLYGON, "limit": 0}),
              "limit", "Input should be greater than or equal to 1"),
    ],
)

OPS[("post", f"{P}/spatial/intersects")] = Op(
    summary="Features intersecting a geometry",
    description=(
        "Featureهایی که با Geometry ورودی (هر نوع معتبر) تقاطع دارند. بدنه مثل `within` است.\n\n"
        "**محدودیت‌های فعلی:** تقاطع واقعی محاسبه نمی‌شود، بازه مختصات بررسی نمی‌شود (ISS-05)؛ نتیجه همیشه Feature نمونه است."),
    ok=200, ok_description="`FeatureCollection` همراه با `meta` صفحه‌بندی.",
    error_descriptions={404: "`layer_id` وجود ندارد.", 422: "`geometry` ناقص/نامعتبر یا `limit`/`offset` خارج از بازه."},
    request_examples={"polygon": {"summary": "Polygon روی تهران", "value": {"geometry": POLYGON}}},
    examples=[
        Ex(200, "found", "Feature متقاطع", success(FC, page_meta(1, 1, 100, 0)),
           Req("POST", f"{P}/spatial/intersects", {"geometry": POLYGON})),
        ex404_layer(Req("POST", f"{P}/spatial/intersects", {"geometry": POLYGON, "layer_id": "zz"})),
        ex422("geometry_missing", "geometry ارسال نشده", Req("POST", f"{P}/spatial/intersects", {"layer_id": "l_01"}),
              "geometry", "Field required"),
    ],
)

OPS[("get", f"{P}/spatial/distance")] = Op(
    summary="Distance between two points",
    description=(
        "فاصله بین دو نقطه. چهار پارامتر `from_lat`، `from_lng`، `to_lat`، `to_lng` همگی اجباری‌اند.\n\n"
        "**Stub:** مقدار فاصله **ثابت** (`1234.5` متر) است و از مختصات محاسبه نمی‌شود؛ فقط اعتبارسنجی ورودی واقعی است."),
    ok=200, ok_description="فاصله به متر و کیلومتر.",
    error_descriptions={422: "پارامتر ناقص، غیرعددی یا خارج از بازه."},
    examples=[
        Ex(200, "ok", "فاصله دو نقطه (مقدار ثابت Stub)", success({"distance_m": 1234.5, "distance_km": 1.235, "method": "geography"}),
           Req("GET", f"{P}/spatial/distance?from_lat=35.7&from_lng=51.4&to_lat=35.71&to_lng=51.41")),
        ex422("missing_parameter", "to_lng ارسال نشده", Req("GET", f"{P}/spatial/distance?from_lat=35.7&from_lng=51.4&to_lat=35.71"),
              "to_lng", "Field required"),
    ],
)

OPS[("post", f"{P}/spatial/buffer")] = Op(
    summary="Create a buffer around a geometry",
    description=(
        "ساخت Buffer (حاشیه) به‌فاصله `distance` متر حول Geometry.\n\n"
        "* `distance` در (0, 100000] متر؛ `segments` بین 4 و 64 (پیش‌فرض 8).\n\n"
        "**Stub:** پاسخ یک Polygon **ثابت** با `area_m2 = 3141592.65` است و از ورودی محاسبه نمی‌شود؛ فقط `distance_m` بازتاب `distance` ورودی است."),
    ok=200, ok_description="یک GeoJSON `Feature` از نوع Polygon.",
    error_descriptions={422: "`distance`/`segments` خارج از بازه یا `geometry` ناقص."},
    request_examples={"point_500m": {"summary": "Buffer ۵۰۰ متری حول یک نقطه", "value": {"geometry": POINT, "distance": 500}}},
    examples=[
        Ex(200, "ok", "Buffer ۵۰۰ متری (هندسه ثابت Stub)",
           success({"type": "Feature",
                    "geometry": {"type": "Polygon", "coordinates": [[[51.38, 35.68], [51.4, 35.68], [51.4, 35.7], [51.38, 35.7], [51.38, 35.68]]]},
                    "properties": {"distance_m": 500.0, "area_m2": 3141592.65}}),
           Req("POST", f"{P}/spatial/buffer", {"geometry": POINT, "distance": 500})),
        ex422("distance_zero", "distance=0", Req("POST", f"{P}/spatial/buffer", {"geometry": POINT, "distance": 0}),
              "distance", "Input should be greater than 0"),
    ],
)

# =============================================================================== parameters
PARAM_DOCS: dict[str, dict] = {
    "layer_id": {"description": "شناسه لایه. در Stub فقط `l_01` وجود دارد؛ مقدار دیگر `404` می‌دهد.", "example": "l_01"},
    "feature_id": {"description": "شناسه Feature داخل لایه. در Stub فقط `f_1001` وجود دارد.", "example": "f_1001"},
    "limit": {"description": "حداکثر تعداد آیتم در هر صفحه. پیش‌فرض و سقف مجاز به endpoint بستگی دارد (جدول «صفحه‌بندی» در توضیح کلی API).", "example": 10},
    "offset": {"description": "تعداد آیتم‌هایی که از ابتدای نتایج رد می‌شوند (≥ 0). بزرگ‌تر از `meta.total` خطا نیست؛ صفحه خالی برمی‌گردد.", "example": 0},
    "geometry_type": {"description": "فیلتر لایه‌ها بر اساس نوع Geometry. حساس به حروف.", "example": "Point"},
    "bbox": {"description": "محدوده مستطیلی `minLng,minLat,maxLng,maxLat` در EPSG:4326 (۴ عدد با ویرگول، بدون فاصله). "
                            "⚠️ فعلاً فقط اعتبارسنجی می‌شود و نتیجه را فیلتر نمی‌کند (ISS-01).", "example": "51.3,35.6,51.5,35.8"},
    "category": {"description": "فیلتر تطبیق دقیق و حساس به حروف روی `properties.category`.", "example": "hospital"},
    "lat": {"description": "عرض جغرافیایی (latitude)، بین -90 و 90. ⚠️ اول `lat` و بعد `lng`؛ در GeoJSON ترتیب برعکس است.", "example": 35.6892},
    "lng": {"description": "طول جغرافیایی (longitude)، بین -180 و 180.", "example": 51.389},
    "radius": {"description": "شعاع جستجو به متر؛ بزرگ‌تر از 0 و حداکثر 50000.", "example": 1000},
    "k": {"description": "تعداد نزدیک‌ترین نتایج، بین 1 و 50.", "example": 3},
    "from_lat": {"description": "عرض جغرافیایی نقطه مبدأ (-90 تا 90).", "example": 35.7},
    "from_lng": {"description": "طول جغرافیایی نقطه مبدأ (-180 تا 180).", "example": 51.4},
    "to_lat": {"description": "عرض جغرافیایی نقطه مقصد (-90 تا 90).", "example": 35.71},
    "to_lng": {"description": "طول جغرافیایی نقطه مقصد (-180 تا 180).", "example": 51.41},
}
# `layer_id` is a *query* parameter on nearby/nearest (optional filter) but a path parameter elsewhere.
QUERY_LAYER_ID = {"description": "محدود کردن جستجو به یک لایه (اختیاری). لایه ناموجود → `404`.", "example": "l_01"}

# =============================================================================== schemas
SCHEMA_DOCS: dict[str, dict] = {
    "Meta": {"description": "اطلاعات صفحه‌بندی. فقط در پاسخ‌های لیستی مقدار دارد.", "properties": {
        "count": "تعداد آیتم‌های همین صفحه.", "total": "تعداد کل نتایج منطبق، پیش از صفحه‌بندی.",
        "limit": "`limit` اعمال‌شده.", "offset": "`offset` اعمال‌شده."}, "examples": [page_meta()]},
    "ErrorDetail": {"description": "شرح خطا برای یک پارامتر/فیلد.", "properties": {
        "field": "نام پارامتر یا فیلد (فیلد تو در تو با نقطه).", "issue": "توضیح قابل‌خواندن خطا؛ برای منطق برنامه استفاده نشود."},
        "examples": [{"field": "lat", "issue": "Input should be less than or equal to 90"}]},
    "ErrorBody": {"description": "بدنه خطا.", "properties": {
        "code": "کد ثابت خطا (`VALIDATION_ERROR`، `INVALID_BBOX`، `NOT_FOUND`).", "message": "پیام قابل‌خواندن (فارسی).",
        "details": "فهرست خطاهای فیلدی؛ برای خطاهای غیر اعتبارسنجی خالی است."}},
    "ErrorResponse": {"description": "قالب استاندارد همه پاسخ‌های خطای JSON.", "properties": {
        "success": "همیشه `false`.", "error": "جزئیات خطا."},
        "examples": [error("VALIDATION_ERROR", MSG_VALIDATION, [{"field": "lat", "issue": "Input should be less than or equal to 90"}])]},
    "Geometry": {"description": "GeoJSON Geometry (RFC 7946). مختصات `[longitude, latitude]`. ⚠️ ساختار `coordinates` فعلاً اعتبارسنجی نمی‌شود (ISS-05).",
                 "properties": {"type": "نوع Geometry.", "coordinates": "آرایه مختصات؛ عمق آرایه به نوع بستگی دارد (Point: `[lng, lat]`)."},
                 "examples": [POINT, POLYGON]},
    "Layer": {"description": "یک لایه مکانی.", "properties": {
        "id": "شناسه لایه.", "name": "نام لایه.", "description": "توضیح اختیاری.", "geometry_type": "نوع Geometry لایه.",
        "srid": "سیستم مختصات؛ همیشه 4326.", "feature_count": "تعداد Featureهای لایه.", "created_at": "زمان ایجاد (ISO 8601، UTC).",
        "bbox": "محدوده لایه `[minLng, minLat, maxLng, maxLat]`؛ فقط در «جزئیات لایه» مقدار دارد، در غیر این صورت `null`."},
        "examples": [LAYER_DETAIL]},
    "LayerCreate": {"description": "بدنه ایجاد لایه.", "properties": {
        "name": "نام لایه، 1 تا 100 کاراکتر (یکتایی هنوز بررسی نمی‌شود).", "description": "توضیح، حداکثر 500 کاراکتر.",
        "geometry_type": "نوع Geometry لایه.", "srid": "فقط 4326 پذیرفته می‌شود."},
        "examples": [{"name": "Parks", "description": "پارک‌های تهران", "geometry_type": "Point"}]},
    "Feature": {"description": "یک GeoJSON Feature.", "properties": {
        "type": "همیشه `\"Feature\"`.", "id": "شناسه Feature.", "geometry": "Geometry عارضه.",
        "properties": "ویژگی‌های آزاد (مثل `name`، `category`، `layer_id`)."}, "examples": [FEATURE]},
    "FeatureCollection": {"description": "یک GeoJSON FeatureCollection.", "properties": {
        "type": "همیشه `\"FeatureCollection\"`.", "features": "فهرست Featureها."}, "examples": [FC]},
    "FeatureCreate": {"description": "بدنه ایجاد Feature.", "properties": {
        "type": "باید دقیقاً `\"Feature\"` باشد.", "geometry": "Geometry عارضه.", "properties": "ویژگی‌های آزاد (اختیاری)؛ سقف 10KB هنوز اعمال نمی‌شود."},
        "examples": [{"type": "Feature", "geometry": POINT, "properties": {"name": "نقطه جدید", "category": "park"}}]},
    "FeatureUpdate": {"description": "بدنه ویرایش Feature؛ حداقل یکی از `geometry` یا `properties` الزامی است. `properties` جایگزین کامل می‌شود.",
                      "properties": {"geometry": "Geometry جدید (اختیاری).", "properties": "ویژگی‌های جدید؛ جایگزین کامل قبلی‌ها (اختیاری)."},
                      "examples": [{"properties": {"name": "نام جدید"}}]},
    "WithinBody": {"description": "بدنه جستجوی `within`.", "properties": {
        "geometry": "Polygon یا MultiPolygon.", "layer_id": "محدود کردن به یک لایه (اختیاری).",
        "limit": "1 تا 1000، پیش‌فرض 100.", "offset": "≥ 0، پیش‌فرض 0."}, "examples": [{"geometry": POLYGON, "limit": 10}]},
    "IntersectsBody": {"description": "بدنه جستجوی `intersects`.", "properties": {
        "geometry": "هر Geometry معتبر.", "layer_id": "محدود کردن به یک لایه (اختیاری).",
        "limit": "1 تا 1000، پیش‌فرض 100.", "offset": "≥ 0، پیش‌فرض 0."}, "examples": [{"geometry": POLYGON}]},
    "BufferBody": {"description": "بدنه ساخت Buffer.", "properties": {
        "geometry": "Geometry مبدأ.", "distance": "فاصله Buffer به متر؛ بزرگ‌تر از 0 و حداکثر 100000.",
        "segments": "تعداد قطعات تقریب دایره، 4 تا 64 (پیش‌فرض 8)."}, "examples": [{"geometry": POINT, "distance": 500}]},
    "BufferFeature": {"description": "Feature حاصل از Buffer.", "properties": {
        "type": "همیشه `\"Feature\"`.", "geometry": "Polygon حاصل.", "properties": "`distance_m` (فاصله Buffer) و `area_m2` (مساحت تقریبی)."}},
    "Health": {"description": "وضعیت سرویس.", "properties": {
        "status": "`ok` وقتی سرویس در دسترس است.", "database": "وضعیت دیتابیس؛ فعلاً همیشه `connected`.",
        "version": "نسخه API.", "timestamp": "زمان سرور (ISO 8601، UTC)."}},
    "Deleted": {"description": "نتیجه عملیات حذف.", "properties": {
        "id": "شناسه آیتم حذف‌شده.", "deleted": "`true`.",
        "deleted_features": "تعداد Featureهای حذف‌شده همراه لایه؛ برای حذف Feature مقدار `null`."}},
    "Distance": {"description": "فاصله بین دو نقطه.", "properties": {
        "distance_m": "فاصله به متر.", "distance_km": "فاصله به کیلومتر.", "method": "روش محاسبه: `haversine` یا `geography`."}},
}
SUCCESS_PROPS = {"success": "همیشه `true`.", "data": "محتوای پاسخ؛ ساختار آن در هر endpoint مشخص شده است.",
                 "meta": "اطلاعات صفحه‌بندی (فقط پاسخ‌های لیستی)؛ در بقیه `null`."}


# =============================================================================== installer
def _ref(name: str) -> dict:
    return {"$ref": f"#/components/schemas/{name}"}


def _build_responses(op: Op, old: dict) -> dict:
    responses: dict[str, Any] = {}
    ok_code = str(op.ok)
    content = old[ok_code]["content"]["application/json"]
    ok_examples = {e.name: {"summary": e.summary, "value": e.value} for e in op.examples if e.status == op.ok}
    ok_content = {"application/json": {"schema": content["schema"]}}
    if ok_examples:
        ok_content["application/json"]["examples"] = ok_examples
    responses[ok_code] = {"description": op.ok_description, "content": ok_content}
    for status in sorted({e.status for e in op.examples if e.status != op.ok}):
        examples = {e.name: {"summary": e.summary, "value": e.value} for e in op.examples if e.status == status}
        responses[str(status)] = {
            "description": op.error_descriptions.get(status, "خطا."),
            "content": {"application/json": {"schema": _ref("ErrorResponse"), "examples": examples}},
        }
    return responses


def build_openapi(app) -> dict:
    from fastapi.openapi.utils import get_openapi

    schema = get_openapi(title=app.title, version=app.version, openapi_version=app.openapi_version,
                         description=API_DESCRIPTION.strip(), routes=app.routes, tags=TAGS)
    schemas = schema["components"]["schemas"]

    for path, item in schema["paths"].items():
        for method, operation in item.items():
            doc = OPS.get((method, path))
            if doc is None:
                # A route added without documentation must never break /openapi.json, Swagger UI or ReDoc.
                # It keeps FastAPI's auto-generated entry; tests/test_openapi_docs.py fails and names it.
                continue
            operation["summary"] = doc.summary
            operation["description"] = doc.description
            operation["responses"] = _build_responses(doc, operation["responses"])
            for param in operation.get("parameters", []):
                if param["name"] not in PARAM_DOCS:
                    continue  # new parameter without docs: keep auto entry; the completeness test reports it
                info = dict(PARAM_DOCS[param["name"]])
                if param["name"] == "layer_id" and param["in"] == "query":
                    info = dict(QUERY_LAYER_ID)
                param["description"] = info["description"]
                param["example"] = info["example"]
            if doc.request_examples and "requestBody" in operation:
                operation["requestBody"]["content"]["application/json"]["examples"] = doc.request_examples

    for name, info in SCHEMA_DOCS.items():
        target = schemas[name]
        target["description"] = info["description"]
        for prop, text in info.get("properties", {}).items():
            target["properties"][prop]["description"] = text
        if "examples" in info:
            target["examples"] = info["examples"]
    for name, target in schemas.items():
        if name.startswith("Success_"):
            inner = name[len("Success_"):-1]
            target["description"] = f"پاسخ موفق استاندارد؛ `data` از نوع `{inner}`."
            for prop, text in SUCCESS_PROPS.items():
                target["properties"][prop]["description"] = text

    # Request validation errors are rendered by our own handler (ErrorResponse), never FastAPI's default model.
    # (Kept only if an undocumented route still points at it, so a missing doc never leaves a dangling $ref.)
    import json
    paths_text = json.dumps(schema["paths"])
    if "#/components/schemas/HTTPValidationError" not in paths_text:
        schemas.pop("HTTPValidationError", None)
        if "#/components/schemas/ValidationError" not in json.dumps(schemas):
            schemas.pop("ValidationError", None)
    return schema


def install(app) -> None:
    """Attach the documentation to ``app``. Call once, after all routes are registered."""
    app.description = API_DESCRIPTION.strip()
    app.openapi_tags = TAGS

    def custom_openapi():
        if not app.openapi_schema:
            app.openapi_schema = build_openapi(app)
        return app.openapi_schema

    app.openapi = custom_openapi
