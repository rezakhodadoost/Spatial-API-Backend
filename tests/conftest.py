import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.main import app
from cases import NOBODY, Case

RESULTS_FILE = Path(__file__).resolve().parent.parent / "docs" / "testing" / "results" / "last_run.json"
_results: list[dict] = []


@pytest.fixture(scope="session")
def client():
    # raise_server_exceptions=False so that an unhandled error is observed as a 500
    # response (what a real client sees) instead of aborting the test run.
    return TestClient(app, raise_server_exceptions=False)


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
