# Step 08 delivery checklist

| Task | Implementation |
|---|---|
| 1–2 | Versioned contract, modular application |
| 3 | PostGIS migrations and connections |
| 4–8 | Layer/feature CRUD, spatial queries, GeoJSON, filters, pagination, validation |
| 9 | Validated model listing and precomputed prediction lookup |
| 10 | Not applicable: no upload endpoint |
| 11–15 | Indexes/benchmark, integration and unit tests, OpenAPI, Docker, structured logging |

Additional deliverables: example notebook, architecture diagram, portable QGIS project and synthetic map, dataset provenance manifest, executable QA and NDVI preparation, README with reproduction and limitations. CI verifies the API, database, synthetic raster integration, notebook and OpenAPI. QGIS project was reopened locally with 2 valid layers and 1 layout; both example vectors passed QA. NDVI was verified using a two-pixel synthetic test (0.5 and masked NoData).

Remaining acceptance dependencies: authorized original Tehran vector/raster inputs, exact source/licensing and acquisition details, trained model outputs if required by the evaluator, QA and real-data outputs/maps on those inputs. The prior Task 6 tests for real NDVI/LST statistics are deliberately not passed off as synthetic checks. Owner must decide code licensing. No real-world accuracy claim is made.
