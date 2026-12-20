# گزارش فیلترها و صفحه‌بندی

_تولیدشده خودکار در 2026-12-20 08:29 UTC._

> **محدودیت مهم:** Backend فعلی Mock است و فقط **یک** Feature دارد (`f_1001`، بیمارستان، lon 51.389 / lat 35.6892). تست‌های چندصفحه‌ای و مرتب‌سازی تا اتصال داده واقعی skip می‌شوند و خودکار فعال خواهند شد.

## ۱. اثر هر فیلتر و ترکیب آن‌ها (اجرای زنده روی `GET /api/v1/layers/l_01/features`)

| سناریو | query | HTTP | count | total | idها |
|---|---|---|---|---|---|
| بدون فیلتر | `(بدون فیلتر)` | 200 | 1 | 1 | f_1001 |
| bbox شامل داده | `bbox=51.3,35.6,51.5,35.8` | 200 | 1 | 1 | f_1001 |
| bbox دور از داده (انتظار: خالی) | `bbox=0,0,1,1` | 200 | 1 | 1 | f_1001 |
| category منطبق | `category=hospital` | 200 | 1 | 1 | f_1001 |
| category نامنطبق | `category=school` | 200 | 0 | 0 | — |
| bbox + category (هر دو منطبق) | `bbox=51.3,35.6,51.5,35.8&category=hospital` | 200 | 1 | 1 | f_1001 |
| bbox دور + category منطبق (انتظار: خالی) | `bbox=0,0,1,1&category=hospital` | 200 | 1 | 1 | f_1001 |
| bbox + category + صفحه دوم | `bbox=51.3,35.6,51.5,35.8&category=hospital&limit=1&offset=1` | 200 | 0 | 1 | — |
| date (انتظار: فیلتر شود) | `date=2015-06-23` | 200 | 1 | 1 | f_1001 |
| class (انتظار: فیلتر شود) | `class=water` | 200 | 1 | 1 | f_1001 |
| offset بعد از انتها | `offset=500` | 200 | 0 | 1 | — |

نتیجه: ‏`category` و `limit/offset` درست عمل می‌کنند؛ ‏`bbox` فقط اعتبارسنجی می‌شود و فیلتر نمی‌کند (ISS-01)؛ ‏`date` و `class` نادیده گرفته می‌شوند (ISS-10) — در هر دو حالت پاسخ 200 با داده فیلترنشده برمی‌گردد.

## ۲. تست‌های معنایی (فیلتر، ترکیب، صفحه‌بندی)

| تست | نتیجه | توضیح |
|---|---|---|
| `test_bbox_inside_returns_feature` | ✅ passed |  |
| `test_bbox_outside_returns_nothing` | ❌ مغایرت شناخته‌شده | ISS-01: bbox filter is not applied: a bbox far from the data still returns the feature |
| `test_bbox_results_lie_within_bbox` | ✅ passed |  |
| `test_category_match` | ✅ passed |  |
| `test_category_is_case_sensitive_exact_match[school]` | ✅ passed |  |
| `test_category_is_case_sensitive_exact_match[Hospital]` | ✅ passed |  |
| `test_category_is_case_sensitive_exact_match[HOSPITAL]` | ✅ passed |  |
| `test_unknown_category_is_empty_not_error` | ✅ passed |  |
| `test_combined_filters_and_paging[bbox=51.3,35.6,51.5,35.8&category=hospital-expected_ids0]` | ✅ passed |  |
| `test_combined_filters_and_paging[bbox=51.3,35.6,51.5,35.8&category=school-expected_ids1]` | ✅ passed |  |
| `test_combined_filters_and_paging[bbox=51.3,35.6,51.5,35.8&category=hospital&limit=1&offset=0-expected_ids2]` | ✅ passed |  |
| `test_combined_filters_and_paging[bbox=51.3,35.6,51.5,35.8&category=hospital&limit=1&offset=1-expected_ids3]` | ✅ passed |  |
| `test_combined_filters_and_paging[category=hospital&limit=10&offset=0-expected_ids4]` | ✅ passed |  |
| `test_combined_bbox_outside_and_matching_category_is_empty` | ❌ مغایرت شناخته‌شده | ISS-01: bbox ignored, so bbox + category cannot intersect correctly |
| `test_invalid_filter_wins_over_valid_one` | ✅ passed |  |
| `test_all_errors_reported_together` | ✅ passed |  |
| `test_date_filter_excludes_non_matching_records` | ❌ مغایرت شناخته‌شده | ISS-10: date filter is not implemented: parameter is silently ignored |
| `test_class_filter_excludes_non_matching_records` | ❌ مغایرت شناخته‌شده | ISS-10: class filter is not implemented: parameter is silently ignored |
| `test_meta_reflects_request` | ✅ passed |  |
| `test_default_limits_per_endpoint` | ✅ passed |  |
| `test_offset_beyond_total_is_empty_with_correct_total` | ✅ passed |  |
| `test_total_is_independent_of_page` | ✅ passed |  |
| `test_pages_do_not_overlap_and_cover_total` | ⏭ skipped | Skipped: mock backend has only 1 feature(s); needs >= 3 seeded features to walk pages |
| `test_nearby_sorted_by_distance` | ⏭ skipped | Skipped: needs >= 2 features within radius |

## ۳. ورودی‌های limit / offset

| ID | شرح | درخواست | انتظار | واقعی | نتیجه |
|---|---|---|---|---|---|
| PAGE-01 | defaults (no limit/offset) | `GET /layers/l_01/features` | 200 | 200 | ✅ |
| PAGE-02 | limit=1 | `GET /layers/l_01/features?limit=1` | 200 | 200 | ✅ |
| PAGE-03 | limit=1000 (max) | `GET /layers/l_01/features?limit=1000` | 200 | 200 | ✅ |
| PAGE-04 | limit=1&offset=0 | `GET /layers/l_01/features?limit=1&offset=0` | 200 | 200 | ✅ |
| PAGE-05 | offset beyond total -> empty page, not error | `GET /layers/l_01/features?offset=100000` | 200 | 200 | ✅ |
| PAGE-06 | offset only (limit takes default) | `GET /layers/l_01/features?offset=1` | 200 | 200 | ✅ |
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
| PAGE-23 | nearby: limit=500 (max) | `GET /spatial/nearby?lat=35.7&lng=51.4&radius=500&limit=500` | 200 | 200 | ✅ |
| PAGE-24 | nearby: limit=501 | `GET /spatial/nearby?lat=35.7&lng=51.4&radius=500&limit=501` | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| PAGE-25 | layers: limit=100 (max) | `GET /layers?limit=100` | 200 | 200 | ✅ |
| PAGE-26 | layers: limit=101 | `GET /layers?limit=101` | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| PAGE-27 | layers: offset=-1 | `GET /layers?offset=-1` | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| PAGE-28 | layers: invalid geometry_type | `GET /layers?geometry_type=Foo` | 422 VALIDATION_ERROR | 422 VALIDATION_ERROR | ✅ |
| PAGE-29 | layers: valid geometry_type | `GET /layers?geometry_type=Point` | 200 | 200 | ✅ |

## ۴. نمونه درخواست و پاسخ

نمونه‌های کامل (JSON واقعی) در `docs/testing/samples/success_responses.json` و `error_responses.json` است: `list_features_bbox_category`, `list_features_page_beyond_total`, `nearby`, `nearest`, `within`.
