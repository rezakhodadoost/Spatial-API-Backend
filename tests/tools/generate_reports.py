"""Generate the testing deliverables from a real run against backend/main.py.

    python tests/tools/generate_reports.py

Outputs (all under docs/testing/):
    Test_Report.md, Valid_Invalid_Inputs.md, Coordinate_Date_Bounds_Report.md,
    Filters_Pagination_Report.md, samples/success_responses.json,
    samples/error_responses.json, evidence/*.png, results/last_run.json

Nothing in the tables is typed by hand: every "actual" value is produced by sending the
request in tests/cases.py to the application and every count comes from the pytest run.
"""
import collections
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]

from fastapi.testclient import TestClient  # noqa: E402

from backend.main import app  # noqa: E402
from cases import (ALL_CASES, BBOX, CLASS, COORDS, DATE, FEATURES, NEARBY, NOBODY,  # noqa: E402
                   P, PAGING, POLY, ROUTING, BODY)

OUT = ROOT / "docs" / "testing"
client = TestClient(app, raise_server_exceptions=False)

ISSUE_TITLE = {
    "ISS-01": "فیلتر bbox اعمال نمی‌شود",
    "ISS-02": "JSON خراب ← 422 به‌جای 400 BAD_REQUEST",
    "ISS-03": "پاسخ 405 در قالب استاندارد خطا نیست",
    "ISS-04": "Content-Type نامعتبر ← 422 به‌جای 415",
    "ISS-05": "Geometry/مختصات بدنه بررسی نمی‌شود",
    "ISS-06": "within نوع Point را می‌پذیرد",
    "ISS-07": "Polygon باز/نامعتبر پذیرفته می‌شود",
    "ISS-08": "پارامتر ناشناخته/تکراری رد نمی‌شود",
    "ISS-10": "فیلترهای date و class پیاده‌سازی نشده‌اند",
    "ISS-11": "endpoint های /predict و /models وجود ندارند",
    "ISS-13": "بررسی محدوده مطالعه (تهران) انجام نمی‌شود",
    "ISS-14": "پارسِ سهل‌گیرانه اعداد (1e1، .5، 10.0)",
    "ISS-15": "nearby/nearest بدون distance_m و meta ناقص",
    "ISS-16": "کلید meta: null در پاسخ‌های غیرلیستی",
    "ISS-19": "محدودیت حجم properties (413) اعمال نمی‌شود",
    "ISS-20": "نبود X-Request-ID / request_id در پاسخ‌ها",
}


# ------------------------------------------------------------------ helpers
def send(case):
    kw = {}
    if case.body is not NOBODY:
        kw["json"] = case.body
    if case.raw is not None:
        kw["content"] = case.raw
    if case.ctype:
        kw["headers"] = {"content-type": case.ctype}
    return client.request(case.method, case.url, **kw)


def code_of(resp):
    try:
        j = resp.json()
    except Exception:
        return "-"
    if isinstance(j, dict) and isinstance(j.get("error"), dict):
        return j["error"].get("code", "-")
    if isinstance(j, dict) and "detail" in j:
        return "(framework 'detail')"
    return "-"


def evaluate():
    rows = []
    for c in ALL_CASES:
        r = send(c)
        expected = c.status if isinstance(c.status, tuple) else (c.status,)
        ok_status = r.status_code in expected
        ok_code = c.code is None or code_of(r) == c.code
        rows.append({"case": c, "status": r.status_code, "code": code_of(r), "ok": ok_status and ok_code})
    return rows


def exp_text(c):
    s = "/".join(map(str, c.status)) if isinstance(c.status, tuple) else str(c.status)
    return f"{s} {c.code}" if c.code else s


def mark(row):
    c = row["case"]
    if row["ok"] and not c.issue:
        return "✅"
    if not row["ok"] and c.issue:
        return f"❌ {c.issue}"
    if row["ok"] and c.issue:
        return f"⚠️ رفع‌شده؟ ({c.issue})"
    return "❗ غیرمنتظره"


def req_text(c):
    body = ""
    if c.body is not NOBODY:
        body = " + JSON body"
    elif c.raw is not None:
        body = f" + raw body `{c.raw}` ({c.ctype})"
    return f"`{c.method} {c.url.replace(P, '')}`{body}"


def table(rows):
    out = ["| ID | شرح | درخواست | انتظار | واقعی | نتیجه |", "|---|---|---|---|---|---|"]
    for r in rows:
        c = r["case"]
        actual = f"{r['status']} {r['code']}" if r["code"] != "-" else str(r["status"])
        out.append(f"| {c.id} | {c.desc} | {req_text(c)} | {exp_text(c)} | {actual} | {mark(r)} |")
    return "\n".join(out)


def run_pytest():
    proc = subprocess.run([sys.executable, "-m", "pytest", "-q", "-rN", "--tb=short", "-p", "no:cacheprovider"],
                          cwd=ROOT, capture_output=True, text=True)
    return proc.stdout, proc.returncode


def load_results():
    data = json.loads((OUT / "results" / "last_run.json").read_text(encoding="utf-8"))
    return data["results"]


def endpoint_label(c):
    p = c.path.replace(P, "").replace("l_01", "{layer_id}").replace("/f_1001", "/{feature_id}")
    p = re.sub(r"/layers/(zz|nope)", "/layers/{layer_id}", p)
    p = re.sub(r"/features/(zz|nope)", "/features/{feature_id}", p)
    return f"{c.method} {p}"


# ------------------------------------------------------------------ reports
def write(name, text):
    path = OUT / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.strip() + "\n", encoding="utf-8")


def stats(rows):
    n = len(rows)
    ok = sum(1 for r in rows if mark(r) == "✅")
    defect = sum(1 for r in rows if mark(r).startswith("❌"))
    return n, ok, defect


def report_inputs(rows):
    by_group = collections.defaultdict(list)
    for r in rows:
        by_group[r["case"].group].append(r)
    titles = {"coordinates": "مختصات، شعاع، k و فاصله", "bbox": "bbox", "pagination": "limit / offset / پارامترهای ناشناخته",
              "date": "date / start_date / end_date", "class": "class", "body": "بدنه درخواست‌ها (JSON)",
              "routing": "مسیر و متد"}
    parts = ["# فهرست ورودی‌های معتبر و نامعتبر", "",
             f"_تولیدشده خودکار در {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC از `tests/cases.py` با ارسال واقعی هر درخواست به `backend/main.py`._", "",
             "راهنما: ✅ رفتار مطابق قرارداد · ❌ ISS-xx مغایرت شناخته‌شده (در `Issues_Log.md`) · «انتظار» بر اساس "
             "`API_Contract_Revised.md` و در موارد خاص `Validation_Specification_Revised.md` است.", ""]
    for g in ("coordinates", "bbox", "pagination", "date", "class", "body", "routing"):
        rs = by_group[g]
        valid = [r for r in rs if r["case"].valid]
        invalid = [r for r in rs if not r["case"].valid]
        n, ok, d = stats(rs)
        parts += [f"## {titles[g]}", f"{n} مورد · مطابق: {ok} · مغایرت شناخته‌شده: {d}", ""]
        if valid:
            parts += ["### ورودی‌های معتبر (انتظار: 2xx)", table(valid), ""]
        if invalid:
            parts += ["### ورودی‌های نامعتبر (انتظار: 4xx)", table(invalid), ""]
    write("Valid_Invalid_Inputs.md", "\n".join(parts))


def report_bounds(rows):
    sel = lambda cs: [r for r in rows if r["case"] in cs]  # noqa: E731
    coord, bbox, date = sel(COORDS), sel(BBOX), sel(DATE)
    silently = [r for r in date if r["case"].issue and r["status"] == 200 and not r["case"].valid]
    p = ["# گزارش Bounds مختصات، bbox و تاریخ", "",
         f"_تولیدشده خودکار در {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC._", "",
         "## ۱. قواعد مرجع", "",
         "| مورد | قاعده | منبع |", "|---|---|---|",
         "| lat | −90 ≤ lat ≤ 90 (مرزها شامل) | Contract §2.11 · RFC 7946 |",
         "| lng | −180 ≤ lng ≤ 180 (مرزها شامل) | Contract §2.11 · RFC 7946 |",
         "| ترتیب مختصات | `[longitude, latitude]` | RFC 7946 §3.1.1 |",
         "| radius | 0 < radius ≤ 50000 متر | Contract §2.11 |",
         "| k (nearest) | 1 ≤ k ≤ 50 | Contract §2.12 |",
         "| bbox | `minLng,minLat,maxLng,maxLat`؛ ۴ عدد؛ min ≤ max؛ داخل بازه جهانی؛ خطا ← 400 `INVALID_BBOX` | Contract §2.6 / §4.2 |",
         "| محدوده مطالعه (موقت) | 35.50 ≤ lat ≤ 35.90 و 51.05 ≤ lon ≤ 51.75 | Validation Spec D3 (نیازمند تأیید Data Curation) |",
         "| date | `YYYY-MM-DD`، تقویم میلادی واقعی، از 2015-06-23 تا امروز (UTC)؛ خطا ← 422 | Validation Spec §6 (موقت) |",
         "| بازه زمانی | start ≤ end و حداکثر ۳۶۶ روز؛ خطا ← 400 | Validation Spec C1–C3 (موقت) |", "",
         "## ۲. نتایج بررسی مختصات", table(coord), "",
         "## ۳. نتایج بررسی bbox", table(bbox), "",
         "## ۴. نتایج بررسی تاریخ", "",
         "> ⚠️ ردیف‌های «معتبر» (DATE-01..04) فقط به این دلیل ✅ هستند که Backend پارامتر تاریخ را اصلاً نمی‌خواند؛ "
         "این ردیف‌ها **اثبات صحت فیلتر تاریخ نیستند** و پس از پیاده‌سازی باید با داده دارای تاریخ دوباره بررسی شوند.", "",
         table(date), "",
         "## ۵. جمع‌بندی", ""]
    n, ok, d = stats(coord)
    p.append(f"- **مختصات:** {n} مورد، {ok} مطابق. حدود جهانی (شامل مرزها)، نوع داده، مقدار خالی، NaN/Infinity، ویرگول اعشاری و "
             "ارقام فارسی همگی با 422 رد می‌شوند. مغایرت‌ها: نبود بررسی محدوده تهران (ISS-13) و پذیرش `1e1` و `.5` (ISS-14).")
    n, ok, d = stats(bbox)
    p.append(f"- **bbox:** {n} مورد، {ok} مطابق. قالب و بازه به‌درستی با 400 `INVALID_BBOX` رد می‌شوند؛ اما فیلتر در عمل اعمال نمی‌شود (ISS-01) — "
             "جزئیات در `Filters_Pagination_Report.md`.")
    p.append(f"- **تاریخ:** پارامتر `date`/`start_date`/`end_date` اصلاً پردازش نمی‌شود (ISS-10). از {len([r for r in date if not r['case'].valid])} ورودی نامعتبر، "
             f"**{len(silently)} مورد با 200 و بدون هیچ خطایی پذیرفته می‌شود**؛ یعنی یک client با تاریخ اشتباه، داده فیلترنشده دریافت می‌کند و متوجه خطا نمی‌شود.")
    p.append("- **تناقض مستندات:** Contract برای bbox نامعتبر 400 می‌گیرد، Validation Spec (§۰-۳) 422؛ تست‌ها از Contract پیروی می‌کنند چون Backend بر مبنای آن ساخته شده است (ISS-12).")
    write("Coordinate_Date_Bounds_Report.md", "\n".join(p))


def live(query, label):
    r = client.get(f"{FEATURES}?{query}" if query else FEATURES)
    j = r.json()
    if r.status_code != 200:
        return f"| {label} | `{query or '(بدون فیلتر)'}` | {r.status_code} {code_of(r)} | - | - | - |"
    ids = ", ".join(f["id"] for f in j["data"]["features"]) or "—"
    m = j["meta"]
    return f"| {label} | `{query or '(بدون فیلتر)'}` | {r.status_code} | {m['count']} | {m['total']} | {ids} |"


def report_filters(rows, results):
    paging = [r for r in rows if r["case"] in PAGING]
    scen = [("بدون فیلتر", ""), ("bbox شامل داده", "bbox=51.3,35.6,51.5,35.8"),
            ("bbox دور از داده (انتظار: خالی)", "bbox=0,0,1,1"),
            ("category منطبق", "category=hospital"), ("category نامنطبق", "category=school"),
            ("bbox + category (هر دو منطبق)", "bbox=51.3,35.6,51.5,35.8&category=hospital"),
            ("bbox دور + category منطبق (انتظار: خالی)", "bbox=0,0,1,1&category=hospital"),
            ("bbox + category + صفحه دوم", "bbox=51.3,35.6,51.5,35.8&category=hospital&limit=1&offset=1"),
            ("date (انتظار: فیلتر شود)", "date=2015-06-23"), ("class (انتظار: فیلتر شود)", "class=water"),
            ("offset بعد از انتها", "offset=500")]
    sem = [r for r in results if "test_filters_pagination.py" in r["nodeid"]]
    label = {"passed": "✅ passed", "xfailed": "❌ مغایرت شناخته‌شده", "skipped": "⏭ skipped", "failed": "🔴 failed", "xpassed": "⚠️ xpassed"}
    sem_rows = ["| تست | نتیجه | توضیح |", "|---|---|---|"]
    for r in sem:
        name = r["nodeid"].split("::", 1)[1]
        why = (r["reason"] or "").replace("|", "/")
        sem_rows.append(f"| `{name}` | {label[r['outcome']]} | {why} |")
    p = ["# گزارش فیلترها و صفحه‌بندی", "",
         f"_تولیدشده خودکار در {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC._", "",
         "> **محدودیت مهم:** Backend فعلی Mock است و فقط **یک** Feature دارد (`f_1001`، بیمارستان، lon 51.389 / lat 35.6892). "
         "تست‌های چندصفحه‌ای و مرتب‌سازی تا اتصال داده واقعی skip می‌شوند و خودکار فعال خواهند شد.", "",
         "## ۱. اثر هر فیلتر و ترکیب آن‌ها (اجرای زنده روی `GET /api/v1/layers/l_01/features`)", "",
         "| سناریو | query | HTTP | count | total | idها |", "|---|---|---|---|---|---|"]
    p += [live(q, l) for l, q in scen]
    p += ["", "نتیجه: ‏`category` و `limit/offset` درست عمل می‌کنند؛ ‏`bbox` فقط اعتبارسنجی می‌شود و فیلتر نمی‌کند (ISS-01)؛ "
          "‏`date` و `class` نادیده گرفته می‌شوند (ISS-10) — در هر دو حالت پاسخ 200 با داده فیلترنشده برمی‌گردد.", "",
          "## ۲. تست‌های معنایی (فیلتر، ترکیب، صفحه‌بندی)", ""] + sem_rows
    p += ["", "## ۳. ورودی‌های limit / offset", "", table(paging), "",
          "## ۴. نمونه درخواست و پاسخ", "",
          "نمونه‌های کامل (JSON واقعی) در `docs/testing/samples/success_responses.json` و `error_responses.json` است: "
          "`list_features_bbox_category`, `list_features_page_beyond_total`, `nearby`, `nearest`, `within`."]
    write("Filters_Pagination_Report.md", "\n".join(p))


def report_main(rows, results, pytest_out):
    cnt = collections.Counter(r["outcome"] for r in results)
    total = len(results)
    files = collections.defaultdict(collections.Counter)
    for r in results:
        files[r["nodeid"].split("::")[0].replace("tests/", "")][r["outcome"]] += 1
    issues = collections.Counter(re.match(r"(ISS-\d+)", r["reason"]).group(1) for r in results
                                 if r["outcome"] == "xfailed" and re.match(r"ISS-\d+", r["reason"] or ""))
    eps = collections.defaultdict(lambda: [0, 0, 0])
    for r in rows:
        e = eps[endpoint_label(r["case"])]
        e[0] += 1
        e[1] += mark(r) == "✅"
        e[2] += mark(r).startswith("❌")
    skipped = [r for r in results if r["outcome"] == "skipped"]
    p = ["# گزارش نتایج تست — Spatial API Backend", "",
         "**مسئول:** علی افشار (تست و اعتبارسنجی) · **مرحله:** Task 5، گام ۴ (تست و اعتبارسنجی)  ",
         f"**تاریخ اجرا:** {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC · **Commit مبنا:** `{subprocess.run(['git','rev-parse','--short','HEAD'],cwd=ROOT,capture_output=True,text=True).stdout.strip()}`", "",
         "## ۱. دامنه و مبنا", "",
         "- **تحت تست:** `backend/main.py` (FastAPI، ۱۶ endpoint، داده Mock و بدون PostGIS).",
         "- **مرجع انتظار رفتار:** `docs/api/API_Contract_Revised.md`؛ برای مواردی که Contract ساکت است (date، class، محدوده تهران، پارامتر ناشناخته/تکراری، "
         "`/predict`) `docs/api/Validation_Specification_Revised.md` که خودش «موقت» است. هر مغایرت بین این دو سند در ISS-12 ثبت شده است.",
         "- **خارج از دامنه (فعلاً قابل تست نیست):** اتصال DB واقعی و پاسخ 503، upload، احراز هویت، rate-limit، عملکرد روی داده حجیم.", "",
         "## ۲. نحوه اجرا", "",
         "```bash", "pip install -r requirements-dev.txt", "python -m pytest            # اجرای تست‌ها", "python tests/tools/generate_reports.py   # بازتولید گزارش‌ها و نمونه‌ها",
         "```", "",
         "## ۳. خلاصه نتایج", "",
         f"**{total} تست** · ✅ passed: **{cnt['passed']}** · ❌ مغایرت شناخته‌شده (xfail): **{cnt['xfailed']}** · ⏭ skipped: **{cnt['skipped']}** · "
         f"🔴 failed: **{cnt['failed']}** · ⚠️ xpassed: **{cnt['xpassed']}**", "",
         "خروجی `pytest` سبز است چون هر رفتار نادرست به‌صورت *strict xfail* به یک ISS-xx وصل شده؛ به‌محض رفع مشکل، تست XPASS شده و suite قرمز می‌شود تا علامت حذف شود.", "",
         "| فایل تست | passed | xfail (مغایرت) | skipped |", "|---|---|---|---|"]
    for f, c in sorted(files.items()):
        p.append(f"| `{f}` | {c['passed']} | {c['xfailed']} | {c['skipped']} |")
    p += ["", "## ۴. پوشش به تفکیک endpoint (ماتریس `tests/cases.py`)", "",
          "| Endpoint | موارد | مطابق | مغایرت شناخته‌شده |", "|---|---|---|---|"]
    for e, (n, ok, d) in sorted(eps.items()):
        p.append(f"| `{e}` | {n} | {ok} | {d} |")
    p += ["", "ساختار GeoJSON (FeatureCollection / Feature / Geometry / Properties، ترتیب lon-lat، نبود عضو `crs`) روی ۵ endpoint مکانی در "
          "`test_feature_collection.py` بررسی شده و همگی قبول‌اند.", "",
          "## ۵. مغایرت‌های شناخته‌شده (تعداد تست xfail به‌ازای هر مشکل)", "", "| شناسه | عنوان | تعداد تست |", "|---|---|---|"]
    for k in sorted(issues):
        p.append(f"| {k} | {ISSUE_TITLE.get(k, '')} | {issues[k]} |")
    p += ["", "شرح کامل، شرایط بازتولید، نتیجه مورد انتظار، مسئول و وضعیت در `Issues_Log.md`.", "",
          "## ۶. تست‌های skip‌شده", "", "| تست | دلیل |", "|---|---|"]
    for r in skipped:
        p.append(f"| `{r['nodeid'].split('::', 1)[1]}` | {r['reason'].replace('|', '/')} |")
    p += ["", "## ۷. خروجی خام pytest", "", "```", pytest_out.strip(), "```", "",
          "## ۸. فایل‌های مرتبط", "",
          "- `Valid_Invalid_Inputs.md` — فهرست ورودی‌های معتبر/نامعتبر",
          "- `Coordinate_Date_Bounds_Report.md` — گزارش bounds مختصات و تاریخ",
          "- `Filters_Pagination_Report.md` — گزارش فیلترها و صفحه‌بندی",
          "- `Issues_Log.md` — فهرست مشکلات",
          "- `samples/success_responses.json`, `samples/error_responses.json` — نمونه پاسخ‌ها",
          "- `evidence/*.png` — تصاویر شواهد تست"]
    write("Test_Report.md", "\n".join(p))
    return cnt, files


# ------------------------------------------------------------------ samples
def sample(desc, method, url, body=None, headers=None, raw=None, expected=None, issue=None):
    kw = {}
    if body is not None:
        kw["json"] = body
    if raw is not None:
        kw["content"] = raw
    if headers:
        kw["headers"] = headers
    r = client.request(method, url, **kw)
    try:
        resp_body = r.json()
    except Exception:
        resp_body = r.text
    out = {"description": desc, "request": {"method": method, "url": url}}
    if body is not None:
        out["request"]["json"] = body
    if raw is not None:
        out["request"]["raw_body"] = raw
    if headers:
        out["request"]["headers"] = headers
    out["actual_response"] = {"status": r.status_code, "body": resp_body}
    if expected:
        out["expected_per_contract"] = {"status": expected[0], "error_code": expected[1]}
        out["conforms_to_contract"] = r.status_code == expected[0] and (
            expected[1] is None or (isinstance(resp_body, dict) and resp_body.get("error", {}).get("code") == expected[1]))
    if issue:
        out["known_issue"] = issue
    return out


def write_samples():
    ok = {
        "health": sample("سلامت سرویس", "GET", f"{P}/health"),
        "list_features": sample("لیست Feature ها (پیش‌فرض)", "GET", FEATURES),
        "list_features_bbox_category": sample("bbox + category + limit/offset", "GET",
                                              f"{FEATURES}?bbox=51.3,35.6,51.5,35.8&category=hospital&limit=10&offset=0"),
        "list_features_page_beyond_total": sample("offset بعد از انتها ← صفحه خالی، نه خطا", "GET", f"{FEATURES}?offset=500"),
        "nearby": sample("جستجوی نزدیک", "GET", f"{NEARBY}?lat=35.6892&lng=51.389&radius=1000&category=hospital&limit=2"),
        "nearest": sample("نزدیک‌ترین", "GET", f"{P}/spatial/nearest?lat=35.7&lng=51.4&k=1"),
        "within": sample("Feature های داخل Polygon", "POST", f"{P}/spatial/within", {"geometry": POLY, "limit": 10}),
        "get_feature": sample("یک Feature", "GET", f"{FEATURES}/f_1001"),
        "create_feature": sample("ایجاد Feature", "POST", FEATURES,
                                 {"type": "Feature", "geometry": {"type": "Point", "coordinates": [51.389, 35.6892]},
                                  "properties": {"name": "نقطه جدید", "category": "park"}}),
        "distance": sample("فاصله دو نقطه", "GET", f"{P}/spatial/distance?from_lat=35.7&from_lng=51.4&to_lat=35.71&to_lng=51.41"),
        "buffer": sample("Buffer", "POST", f"{P}/spatial/buffer", {"geometry": {"type": "Point", "coordinates": [51.389, 35.6892]}, "distance": 500}),
    }
    note = ("نمونه‌های واقعی گرفته‌شده از backend/main.py (Mock). مقادیر مانند distance_m و ابعاد buffer ثابت و ساختگی‌اند؛ "
            "فقط ساختار پاسخ‌ها اعتبار دارد.")
    (OUT / "samples").mkdir(parents=True, exist_ok=True)
    (OUT / "samples" / "success_responses.json").write_text(
        json.dumps({"_note": note, "samples": ok}, ensure_ascii=False, indent=2), encoding="utf-8")
    V = "VALIDATION_ERROR"
    err = {
        "lat_out_of_range": sample("lat خارج از بازه", "GET", f"{NEARBY}?lat=95&lng=51.4&radius=500", expected=(422, V)),
        "lat_not_a_number": sample("lat غیرعددی", "GET", f"{NEARBY}?lat=abc&lng=51.4&radius=500", expected=(422, V)),
        "lat_comma_decimal": sample("ویرگول به‌جای نقطه اعشار", "GET", f"{NEARBY}?lat=35,7&lng=51.4&radius=500", expected=(422, V)),
        "required_missing_all_errors_at_once": sample("چند خطا هم‌زمان گزارش می‌شود", "GET", f"{NEARBY}?lat=abc&radius=0&limit=0", expected=(422, V)),
        "radius_too_large": sample("radius بیش از سقف", "GET", f"{NEARBY}?lat=35.7&lng=51.4&radius=50001", expected=(422, V)),
        "bbox_wrong_count": sample("bbox با ۳ مقدار", "GET", f"{FEATURES}?bbox=51.3,35.6,51.4", expected=(400, "INVALID_BBOX")),
        "bbox_min_gt_max": sample("minLng > maxLng", "GET", f"{FEATURES}?bbox=51.5,35.6,51.3,35.8", expected=(400, "INVALID_BBOX")),
        "limit_zero": sample("limit=0", "GET", f"{FEATURES}?limit=0", expected=(422, V)),
        "limit_not_integer": sample("limit=10.5", "GET", f"{FEATURES}?limit=10.5", expected=(422, V)),
        "offset_negative": sample("offset=-1", "GET", f"{FEATURES}?offset=-1", expected=(422, V)),
        "layer_not_found": sample("لایه ناموجود", "GET", f"{P}/layers/zz", expected=(404, "NOT_FOUND")),
        "route_not_found": sample("مسیر ناموجود", "GET", f"{P}/nope", expected=(404, "NOT_FOUND")),
        "body_limit_out_of_range": sample("limit=0 در بدنه", "POST", f"{P}/spatial/within", {"geometry": POLY, "limit": 0}, expected=(422, V)),
        "buffer_distance_zero": sample("distance=0", "POST", f"{P}/spatial/buffer", {"geometry": POLY, "distance": 0}, expected=(422, V)),
        "update_feature_empty_body": sample("PUT با بدنه خالی {}", "PUT", f"{FEATURES}/f_1001", {}, expected=(422, V)),
        "DEFECT_malformed_json": sample("JSON خراب — انتظار 400 BAD_REQUEST", "POST", f"{P}/spatial/within", raw="{bad",
                                        headers={"content-type": "application/json"}, expected=(400, "BAD_REQUEST"), issue="ISS-02"),
        "DEFECT_wrong_content_type": sample("Content-Type نادرست — انتظار 415", "POST", f"{P}/spatial/within", raw="x",
                                            headers={"content-type": "text/plain"}, expected=(415, "UNSUPPORTED_MEDIA_TYPE"), issue="ISS-04"),
        "DEFECT_method_not_allowed": sample("متد غیرمجاز — انتظار قالب استاندارد", "DELETE", f"{P}/health",
                                            expected=(405, "METHOD_NOT_ALLOWED"), issue="ISS-03"),
        "DEFECT_invalid_date_accepted": sample("تاریخ نامعتبر پذیرفته می‌شود — انتظار 422", "GET", f"{FEATURES}?date=2025-02-30",
                                               expected=(422, V), issue="ISS-10"),
        "DEFECT_outside_study_area_accepted": sample("نقطه پاریس پذیرفته می‌شود — انتظار 422 OUT_OF_STUDY_AREA", "GET",
                                                     f"{NEARBY}?lat=48.85&lng=2.35&radius=500", expected=(422, "OUT_OF_STUDY_AREA"), issue="ISS-13"),
        "DEFECT_out_of_range_geometry_created": sample("ایجاد Feature با lng=500 — انتظار 422", "POST", FEATURES,
                                                       {"type": "Feature", "geometry": {"type": "Point", "coordinates": [500, 95]}},
                                                       expected=(422, V), issue="ISS-05"),
        "DEFECT_predict_missing_endpoint": sample("POST /predict وجود ندارد — انتظار 200", "POST", f"{P}/predict",
                                                  {"lat": 35.7, "lon": 51.4, "task": "flood_risk"}, expected=(200, None), issue="ISS-11"),
    }
    note = ("ورودی و خروجی خطا. نمونه‌های بدون پیشوند DEFECT_ مطابق Contract هستند؛ نمونه‌های DEFECT_ رفتار واقعی "
            "(معیوب) را همراه با رفتار مورد انتظار نشان می‌دهند.")
    (OUT / "samples" / "error_responses.json").write_text(
        json.dumps({"_note": note, "samples": err}, ensure_ascii=False, indent=2), encoding="utf-8")
    return err


# ------------------------------------------------------------------ evidence images
def render_text_png(lines, path, title, width_chars=None, size=15):
    from PIL import Image, ImageDraw, ImageFont
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", size)
    bold = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", size)
    lh = size + 6
    w = (width_chars or max(len(l) for l in lines)) * (size * 0.602) + 40
    h = lh * (len(lines) + 3) + 30
    img = Image.new("RGB", (int(w), int(h)), "#0f1419")
    d = ImageDraw.Draw(img)
    d.text((20, 14), title, font=bold, fill="#e6e1cf")
    y = 14 + lh * 2
    for l in lines:
        color = "#d8dee9"
        if "FAILED" in l or "failed" in l or "-> 200" in l and "DEFECT" in l:
            color = "#ff6b6b"
        elif "passed" in l and ("xfail" in l or "skipped" in l):
            color = "#7ee787"
        elif "  [" in l and set(l.split("[")[0].strip()) <= set(".xsXF"):
            color = "#8bd5ca"
        d.text((20, y), l, font=font, fill=color)
        y += lh
    img.save(path)


def render_chart(files, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    names = sorted(files)
    passed = [files[n]["passed"] for n in names]
    xf = [files[n]["xfailed"] for n in names]
    sk = [files[n]["skipped"] for n in names]
    fig, ax = plt.subplots(figsize=(9, 4.2), dpi=140)
    y = range(len(names))
    ax.barh(y, passed, color="#2a9d8f", label="passed")
    ax.barh(y, xf, left=passed, color="#e9c46a", label="known defect (strict xfail)")
    ax.barh(y, sk, left=[a + b for a, b in zip(passed, xf)], color="#8d99ae", label="skipped")
    for i, (a, b, c) in enumerate(zip(passed, xf, sk)):
        for val, off in ((a, 0), (b, a), (c, a + b)):
            if val:
                ax.text(off + val / 2, i, str(val), ha="center", va="center", fontsize=9, color="black")
    ax.set_yticks(list(y))
    ax.set_yticklabels(names, fontsize=9)
    ax.invert_yaxis()
    ax.set_xlabel("number of tests")
    ax.set_title("Spatial API - test results by file", fontsize=11)
    ax.legend(loc="lower right", fontsize=8, frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def write_evidence(rows, pytest_out, files):
    ev = OUT / "evidence"
    ev.mkdir(parents=True, exist_ok=True)
    render_text_png(pytest_out.strip().splitlines(), ev / "01_pytest_summary.png", "$ python -m pytest -q")
    render_chart(files, ev / "02_results_by_file.png")
    lines = []
    for g in ("coordinates", "bbox", "date"):
        for r in rows:
            c = r["case"]
            if c.group != g:
                continue
            u = c.url.replace(P, "")
            tag = mark(r).split()[0]
            tag = {"✅": "OK    ", "❌": "DEFECT"}.get(tag, "??    ")
            lines.append(f"{tag} {c.id:<9} {c.method} {u[:78]:<78} -> {r['status']} {r['code'] if r['code'] != '-' else ''}".rstrip())
    render_text_png(lines, ev / "03_coordinate_bbox_date_probe.png",
                    "Coordinate / bbox / date probe (DEFECT = deviates from contract, see Issues_Log.md)", width_chars=150, size=13)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    pytest_out, _ = run_pytest()
    results = load_results()
    rows = evaluate()
    report_inputs(rows)
    report_bounds(rows)
    report_filters(rows, results)
    cnt, files = report_main(rows, results, pytest_out)
    write_samples()
    write_evidence(rows, pytest_out, files)
    print(pytest_out.strip().splitlines()[-1])
    print("generated into", OUT.relative_to(ROOT))


if __name__ == "__main__":
    main()
