# فهرست ورودی‌های معتبر و نامعتبر

_تولیدشده خودکار در 2026-12-20 08:29 UTC از `tests/cases.py` با ارسال واقعی هر درخواست به `backend/main.py`._

راهنما: ✅ رفتار مطابق قرارداد · ❌ ISS-xx مغایرت شناخته‌شده (در `Issues_Log.md`) · «انتظار» بر اساس `API_Contract_Revised.md` و در موارد خاص `Validation_Specification_Revised.md` است.

## مختصات، شعاع، k و فاصله
38 مورد · مطابق: 34 · مغایرت شناخته‌شده: 4

### ورودی‌های معتبر (انتظار: 2xx)
| ID | شرح | درخواست | انتظار | واقعی | نتیجه |
|---|---|---|---|---|---|
| COORD-01 | valid point in Tehran | `GET /spatial/nearby?lat=35.7&lng=51.4&radius=500` | 200 | 200 | ✅ |
| COORD-02 | lower global bound (-90,-180) is inclusive | `GET /spatial/nearby?lat=-90&lng=-180&radius=1` | 200 | 200 | ✅ |
| COORD-03 | upper global bound (90,180) is inclusive | `GET /spatial/nearby?lat=90&lng=180&radius=1` | 200 | 200 | ✅ |
| COORD-04 | Tehran study-area SW corner (35.5, 51.05) | `GET /spatial/nearby?lat=35.5&lng=51.05&radius=500` | 200 | 200 | ✅ |
| COORD-23 | radius = 50000 m (inclusive max) | `GET /spatial/nearby?lat=35.7&lng=51.4&radius=50000` | 200 | 200 | ✅ |
| COORD-24 | radius tiny but > 0 | `GET /spatial/nearby?lat=35.7&lng=51.4&radius=0.0001` | 200 | 200 | ✅ |
| NEAREST-01 | nearest: k=1 (default) | `GET /spatial/nearest?lat=35.7&lng=51.4` | 200 | 200 | ✅ |
| NEAREST-02 | nearest: k=50 (max) | `GET /spatial/nearest?lat=35.7&lng=51.4&k=50` | 200 | 200 | ✅ |
| DIST-01 | distance: two valid points | `GET /spatial/distance?from_lat=35.7&from_lng=51.4&to_lat=35.71&to_lng=51.41` | 200 | 200 | ✅ |

### ورودی‌های نامعتبر (انتظار: 4xx)
| ID | شرح | درخواست | انتظار | واقعی | نتیجه |
|---|---|---|---|---|---|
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
| COORD-25 | valid global point outside Tehran (Paris) | `GET /spatial/nearby?lat=48.85&lng=2.35&radius=500` | 422 OUT_OF_STUDY_AREA | 200 | ❌ ISS-13 |
| COORD-26 | lat/lng swapped (lat=51.4, lng=35.7) | `GET /spatial/nearby?lat=51.4&lng=35.7&radius=500` | 422 OUT_OF_STUDY_AREA | 200 | ❌ ISS-13 |
| COORD-27 | exponent notation lat=1e1 (spec: reject) | `GET /spatial/nearby?lat=1e1&lng=51.4&radius=500` | 422 VALIDATION_ERROR | 200 | ❌ ISS-14 |
| COORD-28 | lat=.5 without leading zero (spec: reject) | `GET /spatial/nearby?lat=.5&lng=51.4&radius=500` | 422 VALIDATION_ERROR | 200 | ❌ ISS-14 |
| NEAREST-03 | nearest: k=0 | `GET /spatial/nearest?lat=35.7&lng=51.4&k=0` | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| NEAREST-04 | nearest: k=51 | `GET /spatial/nearest?lat=35.7&lng=51.4&k=51` | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| NEAREST-05 | nearest: k=2.5 | `GET /spatial/nearest?lat=35.7&lng=51.4&k=2.5` | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| NEAREST-06 | nearest: lng missing | `GET /spatial/nearest?lat=35.7` | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| NEAREST-07 | nearest: unknown layer_id | `GET /spatial/nearest?lat=35.7&lng=51.4&layer_id=zz` | 404 NOT_FOUND | 404 NOT_FOUND | ✅ |
| DIST-02 | distance: to_lng missing | `GET /spatial/distance?from_lat=35.7&from_lng=51.4&to_lat=35.71` | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| DIST-03 | distance: from_lat=100 | `GET /spatial/distance?from_lat=100&from_lng=51.4&to_lat=35.71&to_lng=51.41` | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |

## bbox
13 مورد · مطابق: 13 · مغایرت شناخته‌شده: 0

### ورودی‌های معتبر (انتظار: 2xx)
| ID | شرح | درخواست | انتظار | واقعی | نتیجه |
|---|---|---|---|---|---|
| BBOX-01 | valid Tehran bbox | `GET /layers/l_01/features?bbox=51.3,35.6,51.5,35.8` | 200 | 200 | ✅ |
| BBOX-02 | valid whole-world bbox | `GET /layers/l_01/features?bbox=-180,-90,180,90` | 200 | 200 | ✅ |

### ورودی‌های نامعتبر (انتظار: 4xx)
| ID | شرح | درخواست | انتظار | واقعی | نتیجه |
|---|---|---|---|---|---|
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

## limit / offset / پارامترهای ناشناخته
29 مورد · مطابق: 26 · مغایرت شناخته‌شده: 3

### ورودی‌های معتبر (انتظار: 2xx)
| ID | شرح | درخواست | انتظار | واقعی | نتیجه |
|---|---|---|---|---|---|
| PAGE-01 | defaults (no limit/offset) | `GET /layers/l_01/features` | 200 | 200 | ✅ |
| PAGE-02 | limit=1 | `GET /layers/l_01/features?limit=1` | 200 | 200 | ✅ |
| PAGE-03 | limit=1000 (max) | `GET /layers/l_01/features?limit=1000` | 200 | 200 | ✅ |
| PAGE-04 | limit=1&offset=0 | `GET /layers/l_01/features?limit=1&offset=0` | 200 | 200 | ✅ |
| PAGE-05 | offset beyond total -> empty page, not error | `GET /layers/l_01/features?offset=100000` | 200 | 200 | ✅ |
| PAGE-06 | offset only (limit takes default) | `GET /layers/l_01/features?offset=1` | 200 | 200 | ✅ |
| PAGE-23 | nearby: limit=500 (max) | `GET /spatial/nearby?lat=35.7&lng=51.4&radius=500&limit=500` | 200 | 200 | ✅ |
| PAGE-25 | layers: limit=100 (max) | `GET /layers?limit=100` | 200 | 200 | ✅ |
| PAGE-29 | layers: valid geometry_type | `GET /layers?geometry_type=Point` | 200 | 200 | ✅ |

### ورودی‌های نامعتبر (انتظار: 4xx)
| ID | شرح | درخواست | انتظار | واقعی | نتیجه |
|---|---|---|---|---|---|
| PAGE-07 | limit=0 | `GET /layers/l_01/features?limit=0` | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| PAGE-08 | limit=1001 | `GET /layers/l_01/features?limit=1001` | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| PAGE-09 | limit negative | `GET /layers/l_01/features?limit=-1` | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| PAGE-10 | limit not a number | `GET /layers/l_01/features?limit=abc` | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| PAGE-11 | limit decimal 10.5 | `GET /layers/l_01/features?limit=10.5` | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| PAGE-12 | limit empty | `GET /layers/l_01/features?limit=` | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| PAGE-13 | limit=1e2 | `GET /layers/l_01/features?limit=1e2` | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| PAGE-14 | limit in Persian digits | `GET /layers/l_01/features?limit=%DB%B2%DB%B0` | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| PAGE-15 | limit above int32 | `GET /layers/l_01/features?limit=2147483648` | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| PAGE-16 | offset negative | `GET /layers/l_01/features?offset=-1` | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| PAGE-17 | offset not a number | `GET /layers/l_01/features?offset=abc` | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| PAGE-18 | offset decimal | `GET /layers/l_01/features?offset=10.5` | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| PAGE-19 | offset empty | `GET /layers/l_01/features?offset=` | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| PAGE-20 | limit=10.0 (spec: integers only) | `GET /layers/l_01/features?limit=10.0` | 422 VALIDATION_ERROR | 200 | ❌ ISS-14 |
| PAGE-21 | duplicated limit (limit=5&limit=10) | `GET /layers/l_01/features?limit=5&limit=10` | 400 DUPLICATE_PARAMETER | 200 | ❌ ISS-08 |
| PAGE-22 | misspelled parameter (limt=5) | `GET /layers/l_01/features?limt=5` | 400 UNKNOWN_PARAMETER | 200 | ❌ ISS-08 |
| PAGE-24 | nearby: limit=501 | `GET /spatial/nearby?lat=35.7&lng=51.4&radius=500&limit=501` | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| PAGE-26 | layers: limit=101 | `GET /layers?limit=101` | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| PAGE-27 | layers: offset=-1 | `GET /layers?offset=-1` | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| PAGE-28 | layers: invalid geometry_type | `GET /layers?geometry_type=Foo` | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |

## date / start_date / end_date
20 مورد · مطابق: 4 · مغایرت شناخته‌شده: 16

### ورودی‌های معتبر (انتظار: 2xx)
| ID | شرح | درخواست | انتظار | واقعی | نتیجه |
|---|---|---|---|---|---|
| DATE-01 | valid date | `GET /layers/l_01/features?date=2025-03-21` | 200 | 200 | ✅ |
| DATE-02 | valid leap day 2024-02-29 | `GET /layers/l_01/features?date=2024-02-29` | 200 | 200 | ✅ |
| DATE-03 | earliest allowed date 2015-06-23 | `GET /layers/l_01/features?date=2015-06-23` | 200 | 200 | ✅ |
| DATE-04 | valid range start_date/end_date | `GET /layers/l_01/features?start_date=2025-01-01&end_date=2025-06-01` | 200 | 200 | ✅ |

### ورودی‌های نامعتبر (انتظار: 4xx)
| ID | شرح | درخواست | انتظار | واقعی | نتیجه |
|---|---|---|---|---|---|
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

## class
3 مورد · مطابق: 0 · مغایرت شناخته‌شده: 3

### ورودی‌های نامعتبر (انتظار: 4xx)
| ID | شرح | درخواست | انتظار | واقعی | نتیجه |
|---|---|---|---|---|---|
| CLASS-01 | unknown enum value class=xyz | `GET /layers/l_01/features?class=xyz` | 422 VALIDATION_ERROR | 200 | ❌ ISS-10 |
| CLASS-02 | upper-case enum value class=Water | `GET /layers/l_01/features?class=Water` | 422 VALIDATION_ERROR | 200 | ❌ ISS-10 |
| CLASS-03 | empty class | `GET /layers/l_01/features?class=` | 422 VALIDATION_ERROR | 200 | ❌ ISS-10 |

## بدنه درخواست‌ها (JSON)
37 مورد · مطابق: 27 · مغایرت شناخته‌شده: 10

### ورودی‌های معتبر (انتظار: 2xx)
| ID | شرح | درخواست | انتظار | واقعی | نتیجه |
|---|---|---|---|---|---|
| BODY-01 | within: valid polygon | `POST /spatial/within` + JSON body | 200 | 200 | ✅ |
| BODY-12 | intersects: valid polygon | `POST /spatial/intersects` + JSON body | 200 | 200 | ✅ |
| BODY-15 | buffer: valid | `POST /spatial/buffer` + JSON body | 200 | 200 | ✅ |
| BODY-21 | create layer: valid | `POST /layers` + JSON body | 201 | 201 | ✅ |
| BODY-28 | create feature: valid point | `POST /layers/l_01/features` + JSON body | 201 | 201 | ✅ |
| BODY-37 | update feature: valid properties | `PUT /layers/l_01/features/f_1001` + JSON body | 200 | 200 | ✅ |

### ورودی‌های نامعتبر (انتظار: 4xx)
| ID | شرح | درخواست | انتظار | واقعی | نتیجه |
|---|---|---|---|---|---|
| BODY-02 | within: limit=0 | `POST /spatial/within` + JSON body | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| BODY-03 | within: limit=1001 | `POST /spatial/within` + JSON body | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| BODY-04 | within: offset=-1 | `POST /spatial/within` + JSON body | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| BODY-05 | within: geometry missing | `POST /spatial/within` + JSON body | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| BODY-06 | within: geometry is a Point (Polygon/MultiPolygon required) | `POST /spatial/within` + JSON body | 422 VALIDATION_ERROR | 200 | ❌ ISS-06 |
| BODY-07 | within: open (unclosed) polygon | `POST /spatial/within` + JSON body | 400 INVALID_GEOMETRY | 200 | ❌ ISS-07 |
| BODY-08 | within: coordinates out of range (500, 95) | `POST /spatial/within` + JSON body | 400/422 | 200 | ❌ ISS-05 |
| BODY-09 | within: unknown layer_id | `POST /spatial/within` + JSON body | 404 NOT_FOUND | 404 NOT_FOUND | ✅ |
| BODY-10 | within: malformed JSON | `POST /spatial/within` + raw body `{bad` (application/json) | 400 BAD_REQUEST | 422 VALIDATION_ERROR | ❌ ISS-02 |
| BODY-11 | within: Content-Type text/plain | `POST /spatial/within` + raw body `x` (text/plain) | 415 UNSUPPORTED_MEDIA_TYPE | 422 VALIDATION_ERROR | ❌ ISS-04 |
| BODY-13 | intersects: unknown layer_id | `POST /spatial/intersects` + JSON body | 404 NOT_FOUND | 404 NOT_FOUND | ✅ |
| BODY-14 | intersects: coordinates out of range | `POST /spatial/intersects` + JSON body | 400/422 | 200 | ❌ ISS-05 |
| BODY-16 | buffer: distance=0 | `POST /spatial/buffer` + JSON body | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| BODY-17 | buffer: distance above 100000 | `POST /spatial/buffer` + JSON body | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| BODY-18 | buffer: segments=3 | `POST /spatial/buffer` + JSON body | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| BODY-19 | buffer: segments=65 | `POST /spatial/buffer` + JSON body | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| BODY-20 | buffer: distance missing | `POST /spatial/buffer` + JSON body | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| BODY-22 | create layer: empty name | `POST /layers` + JSON body | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| BODY-23 | create layer: name of 101 characters | `POST /layers` + JSON body | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| BODY-24 | create layer: srid=3857 | `POST /layers` + JSON body | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| BODY-25 | create layer: geometry_type missing | `POST /layers` + JSON body | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| BODY-26 | create layer: invalid geometry_type | `POST /layers` + JSON body | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| BODY-27 | create layer: malformed JSON | `POST /layers` + raw body `{bad` (application/json) | 400 BAD_REQUEST | 422 VALIDATION_ERROR | ❌ ISS-02 |
| BODY-29 | create feature: lng=500, lat=95 | `POST /layers/l_01/features` + JSON body | 422 VALIDATION_ERROR | 201 | ❌ ISS-05 |
| BODY-30 | create feature: unknown geometry type | `POST /layers/l_01/features` + JSON body | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| BODY-31 | create feature: wrong 'type' member | `POST /layers/l_01/features` + JSON body | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| BODY-32 | create feature: properties larger than 10 KB | `POST /layers/l_01/features` + JSON body | 413 PAYLOAD_TOO_LARGE | 201 | ❌ ISS-19 |
| BODY-33 | create feature: unknown layer | `POST /layers/zz/features` + JSON body | 404 NOT_FOUND | 404 NOT_FOUND | ✅ |
| BODY-34 | create feature: Polygon in a Point layer | `POST /layers/l_01/features` + JSON body | 422 VALIDATION_ERROR | 201 | ❌ ISS-05 |
| BODY-35 | update feature: empty body {} | `PUT /layers/l_01/features/f_1001` + JSON body | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| BODY-36 | update feature: unknown feature | `PUT /layers/l_01/features/nope` + JSON body | 404 NOT_FOUND | 404 NOT_FOUND | ✅ |

## مسیر و متد
6 مورد · مطابق: 5 · مغایرت شناخته‌شده: 1

### ورودی‌های معتبر (انتظار: 2xx)
| ID | شرح | درخواست | انتظار | واقعی | نتیجه |
|---|---|---|---|---|---|
| RES-06 | health | `GET /health` | 200 | 200 | ✅ |

### ورودی‌های نامعتبر (انتظار: 4xx)
| ID | شرح | درخواست | انتظار | واقعی | نتیجه |
|---|---|---|---|---|---|
| RES-01 | unknown route | `GET /nope` | 404 NOT_FOUND | 404 NOT_FOUND | ✅ |
| RES-02 | unknown layer | `GET /layers/zz` | 404 NOT_FOUND | 404 NOT_FOUND | ✅ |
| RES-03 | unknown feature | `GET /layers/l_01/features/zz` | 404 NOT_FOUND | 404 NOT_FOUND | ✅ |
| RES-04 | features of unknown layer | `GET /layers/zz/features` | 404 NOT_FOUND | 404 NOT_FOUND | ✅ |
| RES-05 | DELETE on /health (method not allowed) | `DELETE /health` | 405 METHOD_NOT_ALLOWED | 405 (framework 'detail') | ❌ ISS-03 |
