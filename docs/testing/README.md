# Validation reports and evidence

## Test documentation

- [Testing guide (Task 12)](Testing_Guide.md) — suite layout, run profiles, coverage, fixtures
- [Test report](Test_Report.md)
- [Coordinate and date bounds](Coordinate_Date_Bounds_Report.md)
- [Filters and pagination](Filters_Pagination_Report.md)
- [Valid and invalid inputs](Valid_Invalid_Inputs.md)
- [Issues log](Issues_Log.md)
- [Coverage summary (Task 12)](coverage/coverage_summary.md)
- [Sample requests (Task 12)](samples/sample_requests.md) · [HTTP file](samples/sample_requests.http)

## Screenshots and evidence

- [Pytest summary](evidence/01_pytest_summary.png)
- [Results by file](evidence/02_results_by_file.png)
- [Coordinate, bounding box, and date probe](evidence/03_coordinate_bbox_date_probe.png)

## Response samples

- [Successful responses](samples/success_responses.json)
- [Error responses](samples/error_responses.json)

These files are existing validation artifacts, not a new execution of the test suite.

## Current versus historical test profiles

The four Mock-era modules (`test_cases.py`, `test_error_format.py`, `test_feature_collection.py`, `test_filters_pagination.py`) remain available with `python -m pytest -m legacy_contract --require-postgis -ra`. The normal pytest run selects the current suite only; deselected tests are not successes. See the [root README](../../README.md#current-pytest-suite) for test-database preparation and strict execution. Run the legacy profile before generating the historical matrix reports.
