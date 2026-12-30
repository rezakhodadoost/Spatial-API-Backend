import asyncio
import json
import os
from pathlib import Path

import psycopg
import pytest
from dotenv import dotenv_values
from psycopg.conninfo import conninfo_to_dict
from fastapi.testclient import TestClient

from backend.config.settings import settings
from backend.main import app
from cases import NOBODY, Case

PROJECT_ROOT = Path(__file__).resolve().parents[1]
TEST_ENV_FILE = PROJECT_ROOT / ".env.test"

RESULTS_FILE = Path(__file__).resolve().parent.parent / "docs" / "testing" / "results" / "last_run.json"
_results: list[dict] = []


def pytest_addoption(parser):
    parser.addoption("--require-postgis", action="store_true",
                     help="Fail rather than skip if .env.test is missing.")
    parser.addoption("--require-rasters", action="store_true",
                     help="Fail rather than skip if required raster inputs are missing.")


@pytest.fixture(scope="session")
def test_config(request):
    if not TEST_ENV_FILE.is_file():
        message = "Create .env.test from .env.test.example and prepare spatial_test_db."
        if request.config.getoption("--require-postgis"):
            pytest.fail(message, pytrace=False)
        pytest.skip(message)

    config = dotenv_values(TEST_ENV_FILE)
    url = config.get("DATABASE_URL")
    try:
        # Validate before attempting any connection. Never fall back to .env.
        valid = bool(url) and conninfo_to_dict(url).get("dbname") == "spatial_test_db"
    except psycopg.Error:
        valid = False
    if not valid:
        pytest.fail("Tests must use the dedicated spatial_test_db database.", pytrace=False)
    return config


@pytest.fixture(scope="session")
def database_url(test_config):
    url = test_config["DATABASE_URL"]
    try:
        with psycopg.connect(url, connect_timeout=5) as connection:
            name, version, layers, features = connection.execute(
                "SELECT current_database(), PostGIS_Version(), "
                "to_regclass('layers'), to_regclass('features')"
            ).fetchone()
            ready = name == "spatial_test_db" and all((version, layers, features))
    except psycopg.Error:
        pytest.fail("Cannot connect to spatial_test_db or PostGIS is missing. "
                    "Check .env.test and run scripts/prepare_test_db.py.", pytrace=False)
    if not ready:
        pytest.fail("spatial_test_db is missing PostGIS or required tables. "
                    "Run scripts/prepare_test_db.py.", pytrace=False)
    return url


@pytest.fixture(scope="module")
def selector_event_loop():
    # psycopg async connections require a selector event loop on Windows.
    if os.name == "nt":
        previous_policy = asyncio.get_event_loop_policy()
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
        try:
            yield
        finally:
            asyncio.set_event_loop_policy(previous_policy)
    else:
        yield


@pytest.fixture(scope="module")
def postgis_client(database_url, test_config, selector_event_loop):
    # TestClient's context manager executes FastAPI's lifespan on the same
    # event loop as requests. Always close the pool before restoring settings.
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(settings, "DATABASE_URL", database_url)
        patch.setattr(settings, "DB_POOL_MIN_SIZE", int(test_config.get("DB_POOL_MIN_SIZE") or 1))
        patch.setattr(settings, "DB_POOL_MAX_SIZE", int(test_config.get("DB_POOL_MAX_SIZE") or 4))
        with TestClient(app, raise_server_exceptions=False) as test_client:
            yield test_client


@pytest.fixture(scope="module")
def offline_client():
    # Unit/HTTP-only tests must not start a connection to the developer's DB.
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(settings, "DATABASE_URL", "")
        with TestClient(app, raise_server_exceptions=False) as test_client:
            yield test_client


@pytest.fixture
def client(request):
    # Legacy contract tests need PostGIS to expose actual contract mismatches,
    # not spurious 503s from an unstarted connection pool.
    if request.node.get_closest_marker("legacy_contract"):
        return request.getfixturevalue("postgis_client")
    return request.getfixturevalue("offline_client")


def require_raster(request, filename):
    if not (PROJECT_ROOT / "data" / "processed" / "raster" / filename).is_file():
        message = f"Missing raster input: {filename}. See README for real and synthetic testing."
        if request.config.getoption("--require-rasters"):
            pytest.fail(message, pytrace=False)
        pytest.skip(message)


@pytest.fixture
def ndvi_raster(request):
    require_raster(request, "tehran_ndvi_2021-09-14.tif")


@pytest.fixture
def lst_raster(request):
    require_raster(request, "tehran_lst_2021-09-13.tif")


@pytest.fixture
def landcover_raster(request):
    require_raster(request, "tehran_landcover_2021.tif")


def send(client: TestClient, case: Case):
    kwargs = {}
    if case.body is not NOBODY:
        kwargs["json"] = case.body
    if case.raw is not None:
        kwargs["content"] = case.raw
    if case.ctype:
        kwargs["headers"] = {"content-type": case.ctype}
    return client.request(case.method, case.url, **kwargs)


def issue_marks(issue_id: str, reason: str) -> list:
    """Marks for pytest.param(..., marks=...): strict xfail tied to docs/testing/Issues_Log.md."""
    return [pytest.mark.known_issue, pytest.mark.xfail(reason=f"{issue_id}: {reason}", strict=True)]


def known_issue(issue_id: str, reason: str):
    """Decorator form of issue_marks()."""
    def deco(fn):
        for mark in issue_marks(issue_id, reason):
            fn = mark(fn)
        return fn
    return deco


# ------------------------------------------------------------------ results dump
def pytest_runtest_logreport(report):
    """Collect one record per test so reports can be generated from a real run."""
    if report.when == "call" or (report.when == "setup" and report.skipped):
        outcome = report.outcome
        reason = ""
        if hasattr(report, "wasxfail"):
            outcome = "xpassed" if report.passed else "xfailed"
            reason = report.wasxfail
        elif report.skipped:
            reason = str(report.longrepr[-1]) if isinstance(report.longrepr, tuple) else str(report.longrepr)
        _results.append({"nodeid": report.nodeid, "outcome": outcome, "reason": reason,
                         "duration": round(report.duration, 4)})


def pytest_sessionfinish(session, exitstatus):
    RESULTS_FILE.parent.mkdir(parents=True, exist_ok=True)
    RESULTS_FILE.write_text(json.dumps({"exitstatus": int(exitstatus), "results": _results},
                                       ensure_ascii=False, indent=2), encoding="utf-8")
