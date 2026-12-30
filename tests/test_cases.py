"""Data-driven validation tests: one pytest test per row of tests/cases.py."""
import pytest

# Historical Mock-era contract; run explicitly for gap analysis.
pytestmark = pytest.mark.legacy_contract

from cases import ALL_CASES
from conftest import issue_marks, send


def _param(case):
    marks = issue_marks(case.issue, case.desc) if case.issue else []
    return pytest.param(case, id=case.id, marks=marks)


@pytest.mark.parametrize("case", [_param(c) for c in ALL_CASES])
def test_case(client, case):
    r = send(client, case)
    expected = case.status if isinstance(case.status, tuple) else (case.status,)
    assert r.status_code in expected, f"{case.id}: expected {expected}, got {r.status_code}: {r.text[:200]}"
    body = r.json()
    if case.valid:
        assert body["success"] is True
        assert "error" not in body
    else:
        assert body["success"] is False
        if case.code:
            assert body["error"]["code"] == case.code
